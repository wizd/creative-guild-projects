// Configuration page and a small JSON API.
//   GET  /api/state   GET /api/screen (raw 1024 byte framebuffer)   GET /api/config
//   POST /api/config (form encoded)   POST /api/action?do=press|switch|left|right
// POSTs need an "X-Pomodoro" header: browsers refuse to send it cross-site, which stops
// other web pages from driving the clock through the user's browser.
#include "web.h"

#include <stdio.h>
#include <string.h>
#include <time.h>

#include "app.h"
#include "esp_app_desc.h"
#include "esp_http_server.h"
#include "esp_log.h"

static const char *TAG = "web";
extern const char index_html[] asm("_binary_index_html_start");

static esp_err_t send_json(httpd_req_t *req, const char *json)
{
    httpd_resp_set_type(req, "application/json");
    httpd_resp_set_hdr(req, "Cache-Control", "no-store");
    return httpd_resp_sendstr(req, json);
}

static bool allowed(httpd_req_t *req)
{
    if (httpd_req_get_hdr_value_len(req, "X-Pomodoro") > 0)
        return true;
    httpd_resp_send_err(req, HTTPD_403_FORBIDDEN, "missing X-Pomodoro header");
    return false;
}

static esp_err_t get_index(httpd_req_t *req)
{
    app_send(&(app_command_t){.id = APP_TOUCH});
    httpd_resp_set_type(req, "text/html; charset=utf-8");
    return httpd_resp_sendstr(req, index_html);
}

static esp_err_t get_state(httpd_req_t *req)
{
    static const char *const phases[] = {"work", "short", "long"}, *const runs[] = {"ready", "running", "paused"};
    static const char *const nets[] = {"off", "setup", "connecting", "online"};
    app_snapshot_t snap;
    app_get_snapshot(&snap);
    const ui_model_t *m = &snap.model;
    net_info_t net;
    net_get_info(&net);
    char json[320];
    snprintf(json, sizeof json,
             "{\"phase\":\"%s\",\"run\":\"%s\",\"round\":%d,\"rounds\":%d,\"remaining_ms\":%lu,\"permille\":%d,"
             "\"clock\":\"%02d:%02d\",\"clock_set\":%s,\"battery_mv\":%d,\"battery_pct\":%d,\"net\":\"%s\",\"ip\":\"%s\","
             "\"version\":\"%s\"}",
             phases[m->phase], runs[m->run], m->round, m->rounds, (unsigned long)m->remaining_ms, m->permille,
             m->hour < 0 ? 0 : m->hour, m->hour < 0 ? 0 : m->minute, m->hour < 0 ? "false" : "true", snap.battery_mv,
             m->battery_pct, nets[net.state], net.ip, esp_app_get_description()->version);
    return send_json(req, json);
}

static esp_err_t get_screen(httpd_req_t *req)
{
    app_snapshot_t snap;
    app_get_snapshot(&snap);
    httpd_resp_set_type(req, "application/octet-stream");
    httpd_resp_set_hdr(req, "Cache-Control", "no-store");
    return httpd_resp_send(req, (const char *)snap.screen, sizeof snap.screen);
}

static esp_err_t get_config(httpd_req_t *req)
{
    settings_t s;
    char json[640];
    app_get_settings(&s);
    if (!settings_to_json(&s, json, sizeof json))
        return httpd_resp_send_500(req);
    return send_json(req, json);
}

static esp_err_t post_config(httpd_req_t *req)
{
    if (!allowed(req))
        return ESP_OK;
    char body[768];
    if (req->content_len >= sizeof body)
        return httpd_resp_send_err(req, HTTPD_413_CONTENT_TOO_LARGE, "form too large");
    size_t got = 0;
    while (got < req->content_len) {
        int n = httpd_req_recv(req, body + got, req->content_len - got);
        if (n <= 0)
            return ESP_FAIL; // closes the connection
        got += n;
    }
    body[got] = 0;

    app_command_t command = {.id = APP_SETTINGS};
    settings_t before;
    const char *error = "";
    app_get_settings(&before);
    command.settings = before;
    char reply[80];
    if (!settings_parse_form(&command.settings, body, &error)) {
        httpd_resp_set_status(req, "400 Bad Request");
        snprintf(reply, sizeof reply, "{\"ok\":false,\"field\":\"%s\"}", error);
        return send_json(req, reply);
    }
    bool restart = strcmp(before.ssid, command.settings.ssid) || strcmp(before.password, command.settings.password) ||
                   strcmp(before.ntp, command.settings.ntp);
    if (!app_send(&command))
        return httpd_resp_send_500(req);
    snprintf(reply, sizeof reply, "{\"ok\":true,\"restart\":%s}", restart ? "true" : "false");
    return send_json(req, reply);
}

static esp_err_t post_action(httpd_req_t *req)
{
    if (!allowed(req))
        return ESP_OK;
    static const struct { const char *name; app_command_t command; } actions[] = {
        {"press", {.id = APP_PRESS}}, {"switch", {.id = APP_SWITCH}},
        {"left", {.id = APP_ROTATE, .steps = -1}}, {"right", {.id = APP_ROTATE, .steps = 1}},
    };
    char query[32], action[12];
    if (httpd_req_get_url_query_str(req, query, sizeof query) == ESP_OK &&
        httpd_query_key_value(query, "do", action, sizeof action) == ESP_OK)
        for (size_t i = 0; i < sizeof actions / sizeof *actions; i++)
            if (!strcmp(action, actions[i].name))
                return app_send(&actions[i].command) ? send_json(req, "{\"ok\":true}") : httpd_resp_send_500(req);
    return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "unknown action");
}

// Phones probe random URLs to detect captive portals; send them to the page.
static esp_err_t not_found(httpd_req_t *req, httpd_err_code_t err)
{
    net_info_t net;
    net_get_info(&net);
    if (net.state != UI_NET_SETUP || req->method != HTTP_GET)
        return httpd_resp_send_err(req, HTTPD_404_NOT_FOUND, "not found");
    httpd_resp_set_status(req, "302 Found");
    httpd_resp_set_hdr(req, "Location", "http://192.168.4.1/");
    return httpd_resp_send(req, NULL, 0);
}

void web_start(void)
{
    httpd_config_t cfg = HTTPD_DEFAULT_CONFIG();
    cfg.stack_size = 8192;
    cfg.lru_purge_enable = true;
    httpd_handle_t server;
    if (httpd_start(&server, &cfg) != ESP_OK) {
        ESP_LOGE(TAG, "HTTP server did not start");
        return;
    }
    static const httpd_uri_t routes[] = {
        {.uri = "/", .method = HTTP_GET, .handler = get_index},
        {.uri = "/api/state", .method = HTTP_GET, .handler = get_state},
        {.uri = "/api/screen", .method = HTTP_GET, .handler = get_screen},
        {.uri = "/api/config", .method = HTTP_GET, .handler = get_config},
        {.uri = "/api/config", .method = HTTP_POST, .handler = post_config},
        {.uri = "/api/action", .method = HTTP_POST, .handler = post_action},
    };
    for (size_t i = 0; i < sizeof routes / sizeof *routes; i++)
        ESP_ERROR_CHECK(httpd_register_uri_handler(server, &routes[i]));
    httpd_register_err_handler(server, HTTPD_404_NOT_FOUND, not_found);
}
