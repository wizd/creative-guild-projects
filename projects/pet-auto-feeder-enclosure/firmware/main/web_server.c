#include "web_server.h"

#include <stdlib.h>
#include <string.h>
#include "esp_http_server.h"
#include "esp_log.h"
#include "feed_engine.h"
#include "feed_log.h"
#include "ir_sensor.h"
#include "scheduler.h"
#include "servo_gate.h"
#include "web_api.h"
#include "wifi_ntp.h"

static const char *TAG = "web_server";

#define MAX_REQ_BODY_LEN 1024

/* Embedded SPA via EMBED_TXTFILES in main/CMakeLists.txt */
extern const char index_html_start[] __asm__("_binary_index_html_start");
extern const char index_html_end[]   __asm__("_binary_index_html_end");

static httpd_handle_t s_server = NULL;

static esp_err_t send_json(httpd_req_t *req, const char *status, char *json_heap)
{
    if (!json_heap) {
        httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "OOM");
        return ESP_ERR_NO_MEM;
    }
    httpd_resp_set_status(req, status);
    httpd_resp_set_type(req, "application/json; charset=utf-8");
    httpd_resp_set_hdr(req, "Cache-Control", "no-store");
    esp_err_t err = httpd_resp_send(req, json_heap, HTTPD_RESP_USE_STRLEN);
    free(json_heap);
    return err;
}

static bool read_req_body(httpd_req_t *req, char *buf, size_t cap)
{
    if (req->content_len == 0) {
        buf[0] = '\0';
        return true;
    }
    if (req->content_len >= cap) {
        return false;
    }
    size_t received = 0;
    while (received < req->content_len) {
        int r = httpd_req_recv(req, buf + received, req->content_len - received);
        if (r <= 0) {
            return false;
        }
        received += (size_t)r;
    }
    buf[received] = '\0';
    return true;
}

static bool require_auth(httpd_req_t *req)
{
    feeder_settings_t cfg;
    feed_engine_get_settings(&cfg);
    if (cfg.api_token[0] == '\0') {
        return true;
    }
    char provided[FEEDER_TOKEN_LEN + 8];
    memset(provided, 0, sizeof(provided));
    if (httpd_req_get_hdr_value_str(req, "X-API-Token", provided, sizeof(provided)) != ESP_OK) {
        httpd_resp_set_status(req, "401 Unauthorized");
        httpd_resp_set_type(req, "application/json");
        httpd_resp_sendstr(req, "{\"ok\":false,\"error\":\"unauthorized\"}");
        return false;
    }
    if (!web_api_check_token(cfg.api_token, provided)) {
        httpd_resp_set_status(req, "401 Unauthorized");
        httpd_resp_set_type(req, "application/json");
        httpd_resp_sendstr(req, "{\"ok\":false,\"error\":\"invalid_token\"}");
        return false;
    }
    return true;
}

static esp_err_t handle_index(httpd_req_t *req)
{
    httpd_resp_set_type(req, "text/html; charset=utf-8");
    httpd_resp_set_hdr(req, "Cache-Control", "no-cache");
    size_t len = (size_t)(index_html_end - index_html_start);
    if (len > 0 && index_html_start[len - 1] == '\0') {
        len--;
    }
    return httpd_resp_send(req, index_html_start, (ssize_t)len);
}

static esp_err_t handle_captive_redirect(httpd_req_t *req)
{
    httpd_resp_set_status(req, "302 Found");
    httpd_resp_set_hdr(req, "Location", "http://192.168.4.1/");
    return httpd_resp_send(req, NULL, 0);
}

static esp_err_t handle_get_status(httpd_req_t *req)
{
    net_status_t net;
    ir_status_t ir;
    servo_status_t servo;
    feed_stats_t stats;
    next_schedule_info_t next;
    feeder_settings_t cfg;
    struct tm lt;
    int64_t now_ts = 0;

    wifi_ntp_get_status(&net);
    ir_sensor_get_status(&ir);
    servo_gate_get_status(&servo);
    feed_engine_get_settings(&cfg);
    (void)wifi_ntp_get_local_time(&lt, &now_ts);
    feed_log_compute_stats(now_ts, &stats);
    scheduler_get_next(&lt, &next);

    char *json = web_api_build_status_json(&net, &ir, &servo, &stats, &next, &cfg);
    return send_json(req, "200 OK", json);
}

static esp_err_t handle_post_feed(httpd_req_t *req)
{
    if (!require_auth(req)) return ESP_OK;

    char body[MAX_REQ_BODY_LEN];
    if (!read_req_body(req, body, sizeof(body))) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Body too large");
        return ESP_OK;
    }

    uint8_t portions = 1;
    feed_source_t src = FEED_SRC_WEB;
    if (!web_api_parse_feed_req(body, &portions, &src)) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Invalid feed payload");
        return ESP_OK;
    }

    feed_log_entry_t entry;
    memset(&entry, 0, sizeof(entry));
    feed_result_t res = feed_engine_dispense(portions, src, 0, &entry);
    const char *http_st = (res == FEED_RES_BUSY) ? "409 Conflict" : "200 OK";
    return send_json(req, http_st, web_api_build_feed_result_json(res, &entry));
}

static esp_err_t handle_get_schedules(httpd_req_t *req)
{
    feed_schedule_t list[FEEDER_MAX_SCHEDULES];
    size_t count = scheduler_list(list);
    return send_json(req, "200 OK", web_api_build_schedules_json(list, count));
}

static esp_err_t handle_post_schedule(httpd_req_t *req)
{
    if (!require_auth(req)) return ESP_OK;

    char body[MAX_REQ_BODY_LEN];
    if (!read_req_body(req, body, sizeof(body))) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Bad body");
        return ESP_OK;
    }
    feed_schedule_t sched;
    if (!web_api_parse_schedule_req(body, &sched)) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Invalid schedule");
        return ESP_OK;
    }
    uint8_t saved_id = 0;
    esp_err_t err = scheduler_upsert(&sched, &saved_id);
    if (err != ESP_OK) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Failed to save schedule");
        return ESP_OK;
    }
    return handle_get_schedules(req);
}

static esp_err_t handle_delete_schedule(httpd_req_t *req)
{
    if (!require_auth(req)) return ESP_OK;

    char query[64];
    char id_str[16];
    if (httpd_req_get_url_query_str(req, query, sizeof(query)) != ESP_OK ||
        httpd_query_key_value(query, "id", id_str, sizeof(id_str)) != ESP_OK) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Missing id");
        return ESP_OK;
    }
    int id = atoi(id_str);
    if (id <= 0 || id > FEEDER_MAX_SCHEDULES) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Invalid id");
        return ESP_OK;
    }
    esp_err_t err = scheduler_delete((uint8_t)id);
    if (err == ESP_ERR_NOT_FOUND) {
        httpd_resp_send_err(req, HTTPD_404_NOT_FOUND, "Schedule not found");
        return ESP_OK;
    }
    return handle_get_schedules(req);
}

static esp_err_t handle_get_logs(httpd_req_t *req)
{
    size_t limit = 50;
    char query[64];
    char lim_str[16];
    if (httpd_req_get_url_query_str(req, query, sizeof(query)) == ESP_OK &&
        httpd_query_key_value(query, "limit", lim_str, sizeof(lim_str)) == ESP_OK) {
        int l = atoi(lim_str);
        if (l > 0 && l <= FEEDER_MAX_LOGS) {
            limit = (size_t)l;
        }
    }

    feed_log_entry_t *buf = calloc(limit, sizeof(feed_log_entry_t));
    if (!buf) {
        httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "OOM");
        return ESP_ERR_NO_MEM;
    }
    size_t count = feed_log_list(buf, limit);

    int64_t now_ts = 0;
    (void)wifi_ntp_get_local_time(NULL, &now_ts);
    feed_stats_t stats;
    feed_log_compute_stats(now_ts, &stats);

    char *json = web_api_build_logs_json(buf, count, &stats);
    free(buf);
    return send_json(req, "200 OK", json);
}

static esp_err_t handle_get_logs_csv(httpd_req_t *req)
{
    const size_t cap = 8192;
    char *csv = malloc(cap);
    if (!csv) {
        httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "OOM");
        return ESP_ERR_NO_MEM;
    }
    size_t len = feed_log_format_csv(csv, cap, FEEDER_MAX_LOGS);
    httpd_resp_set_type(req, "text/csv; charset=utf-8");
    httpd_resp_set_hdr(req, "Content-Disposition", "attachment; filename=\"feeder_logs.csv\"");
    esp_err_t err = httpd_resp_send(req, csv, (ssize_t)len);
    free(csv);
    return err;
}

static esp_err_t handle_delete_logs(httpd_req_t *req)
{
    if (!require_auth(req)) return ESP_OK;
    (void)feed_log_clear();
    httpd_resp_set_type(req, "application/json");
    return httpd_resp_sendstr(req, "{\"ok\":true}");
}

static esp_err_t handle_get_settings(httpd_req_t *req)
{
    feeder_settings_t cfg;
    feed_engine_get_settings(&cfg);
    return send_json(req, "200 OK", web_api_build_settings_json(&cfg));
}

static esp_err_t handle_post_settings(httpd_req_t *req)
{
    if (!require_auth(req)) return ESP_OK;

    char body[MAX_REQ_BODY_LEN];
    if (!read_req_body(req, body, sizeof(body))) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Bad body");
        return ESP_OK;
    }
    feeder_settings_t cur, updated;
    feed_engine_get_settings(&cur);
    if (!web_api_parse_settings_req(body, &cur, &updated)) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Invalid settings");
        return ESP_OK;
    }
    (void)feed_engine_update_settings(&updated);
    return send_json(req, "200 OK", web_api_build_settings_json(&updated));
}

static esp_err_t handle_post_servo_test(httpd_req_t *req)
{
    if (!require_auth(req)) return ESP_OK;

    char body[256];
    if (!read_req_body(req, body, sizeof(body))) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Bad body");
        return ESP_OK;
    }
    feeder_settings_t cfg;
    feed_engine_get_settings(&cfg);
    uint16_t angle = 0;
    if (!web_api_parse_servo_test_req(body, &cfg, &angle)) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Invalid angle/action");
        return ESP_OK;
    }
    esp_err_t err = servo_gate_set_angle(angle, true);
    if (err != ESP_OK) {
        httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "Servo busy or error");
        return ESP_OK;
    }
    char resp[96];
    snprintf(resp, sizeof(resp), "{\"ok\":true,\"angle\":%u}", angle);
    httpd_resp_set_type(req, "application/json");
    return httpd_resp_sendstr(req, resp);
}

static esp_err_t handle_get_wifi_scan(httpd_req_t *req)
{
    wifi_ap_info_t aps[WIFI_SCAN_MAX_APS];
    size_t count = wifi_ntp_scan(aps);
    return send_json(req, "200 OK", web_api_build_wifi_scan_json(aps, count));
}

static esp_err_t handle_post_wifi_connect(httpd_req_t *req)
{
    if (!require_auth(req)) return ESP_OK;

    char body[256];
    if (!read_req_body(req, body, sizeof(body))) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Bad body");
        return ESP_OK;
    }
    char ssid[FEEDER_SSID_LEN];
    char pass[FEEDER_PASS_LEN];
    if (!web_api_parse_wifi_connect_req(body, ssid, sizeof(ssid), pass, sizeof(pass))) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Missing SSID");
        return ESP_OK;
    }
    httpd_resp_set_type(req, "application/json");
    (void)httpd_resp_sendstr(req, "{\"ok\":true,\"message\":\"connecting\"}");
    (void)wifi_ntp_connect(ssid, pass, true);
    return ESP_OK;
}

static esp_err_t handle_post_wifi_reset(httpd_req_t *req)
{
    if (!require_auth(req)) return ESP_OK;
    httpd_resp_set_type(req, "application/json");
    (void)httpd_resp_sendstr(req, "{\"ok\":true,\"message\":\"ap_portal\"}");
    (void)wifi_ntp_reset_credentials();
    return ESP_OK;
}

esp_err_t web_server_start(void)
{
    if (s_server) {
        return ESP_OK;
    }
    httpd_config_t config = HTTPD_DEFAULT_CONFIG();
    config.max_uri_handlers = 20;
    config.stack_size = 8192;
    config.lru_purge_enable = true;

    esp_err_t err = httpd_start(&s_server, &config);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "Failed to start HTTP server: %s", esp_err_to_name(err));
        return err;
    }

    const httpd_uri_t routes[] = {
        { .uri = "/",                    .method = HTTP_GET,    .handler = handle_index },
        { .uri = "/generate_204",        .method = HTTP_GET,    .handler = handle_captive_redirect },
        { .uri = "/hotspot-detect.html", .method = HTTP_GET,    .handler = handle_captive_redirect },
        { .uri = "/ncsi.txt",            .method = HTTP_GET,    .handler = handle_captive_redirect },
        { .uri = "/api/status",          .method = HTTP_GET,    .handler = handle_get_status },
        { .uri = "/api/feed",            .method = HTTP_POST,   .handler = handle_post_feed },
        { .uri = "/api/schedules",       .method = HTTP_GET,    .handler = handle_get_schedules },
        { .uri = "/api/schedules",       .method = HTTP_POST,   .handler = handle_post_schedule },
        { .uri = "/api/schedules",       .method = HTTP_DELETE, .handler = handle_delete_schedule },
        { .uri = "/api/logs",            .method = HTTP_GET,    .handler = handle_get_logs },
        { .uri = "/api/logs.csv",        .method = HTTP_GET,    .handler = handle_get_logs_csv },
        { .uri = "/api/logs",            .method = HTTP_DELETE, .handler = handle_delete_logs },
        { .uri = "/api/settings",        .method = HTTP_GET,    .handler = handle_get_settings },
        { .uri = "/api/settings",        .method = HTTP_POST,   .handler = handle_post_settings },
        { .uri = "/api/servo/test",      .method = HTTP_POST,   .handler = handle_post_servo_test },
        { .uri = "/api/wifi/scan",       .method = HTTP_GET,    .handler = handle_get_wifi_scan },
        { .uri = "/api/wifi/connect",    .method = HTTP_POST,   .handler = handle_post_wifi_connect },
        { .uri = "/api/wifi/reset",      .method = HTTP_POST,   .handler = handle_post_wifi_reset },
    };

    for (size_t i = 0; i < sizeof(routes) / sizeof(routes[0]); i++) {
        (void)httpd_register_uri_handler(s_server, &routes[i]);
    }

    ESP_LOGI(TAG, "HTTP Web Control Panel & REST API started on port %d", config.server_port);
    return ESP_OK;
}

void web_server_stop(void)
{
    if (s_server) {
        (void)httpd_stop(s_server);
        s_server = NULL;
    }
}
