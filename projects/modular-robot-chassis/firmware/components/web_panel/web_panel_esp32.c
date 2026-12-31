#include "web_panel.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "esp_http_server.h"
#include "esp_log.h"

static const char *TAG = "web_panel";

extern const uint8_t index_html_start[] __asm__("_binary_index_html_start");
extern const uint8_t index_html_end[]   __asm__("_binary_index_html_end");
extern const uint8_t style_css_start[]  __asm__("_binary_style_css_start");
extern const uint8_t style_css_end[]    __asm__("_binary_style_css_end");
extern const uint8_t app_js_start[]     __asm__("_binary_app_js_start");
extern const uint8_t app_js_end[]       __asm__("_binary_app_js_end");

static httpd_handle_t s_server = NULL;
static web_cmd_callback_t s_on_cmd = NULL;
static web_status_json_cb_t s_get_status = NULL;

static esp_err_t send_embedded(httpd_req_t *req, const uint8_t *start, const uint8_t *end, const char *mime) {
    httpd_resp_set_type(req, mime);
    httpd_resp_set_hdr(req, "Cache-Control", "no-cache");
    const size_t len = (size_t)(end - start);
    return httpd_resp_send(req, (const char *)start, (ssize_t)len);
}

static esp_err_t handle_index(httpd_req_t *req) {
    return send_embedded(req, index_html_start, index_html_end, "text/html; charset=utf-8");
}

static esp_err_t handle_css(httpd_req_t *req) {
    return send_embedded(req, style_css_start, style_css_end, "text/css; charset=utf-8");
}

static esp_err_t handle_js(httpd_req_t *req) {
    return send_embedded(req, app_js_start, app_js_end, "application/javascript; charset=utf-8");
}

static esp_err_t handle_api_status(httpd_req_t *req) {
    char buf[768];
    size_t n = 0;
    if (s_get_status) {
        n = s_get_status(buf, sizeof(buf));
    } else {
        n = (size_t)snprintf(buf, sizeof(buf), "{\"ok\":true}");
    }
    httpd_resp_set_type(req, "application/json");
    return httpd_resp_send(req, buf, (ssize_t)n);
}

static esp_err_t handle_api_post_cmd(httpd_req_t *req) {
    char body[256];
    int received = httpd_req_recv(req, body, sizeof(body) - 1);
    if (received < 0) {
        return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "recv failed");
    }
    body[received] = '\0';

    remote_cmd_t cmd;
    if (strcmp(req->uri, "/api/estop") == 0) {
        memset(&cmd, 0, sizeof(cmd));
        cmd.type = REMOTE_CMD_ESTOP;
    } else if (strcmp(req->uri, "/api/odometry/reset") == 0) {
        memset(&cmd, 0, sizeof(cmd));
        cmd.type = REMOTE_CMD_ODOM_RESET;
    } else if (!remote_parse_packet(body, (size_t)received, &cmd)) {
        return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "invalid payload");
    }

    if (s_on_cmd) s_on_cmd(&cmd);
    httpd_resp_set_type(req, "application/json");
    return httpd_resp_sendstr(req, "{\"ok\":true}");
}

static esp_err_t handle_ws(httpd_req_t *req) {
    if (req->method == HTTP_GET) {
        ESP_LOGI(TAG, "WebSocket client connected (fd=%d)", httpd_req_to_sockfd(req));
        return ESP_OK;
    }

    httpd_ws_frame_t ws_pkt;
    memset(&ws_pkt, 0, sizeof(ws_pkt));
    ws_pkt.type = HTTPD_WS_TYPE_TEXT;
    esp_err_t ret = httpd_ws_recv_frame(req, &ws_pkt, 0);
    if (ret != ESP_OK || ws_pkt.len == 0 || ws_pkt.len > 255) {
        return ret;
    }

    uint8_t buf[256];
    ws_pkt.payload = buf;
    ret = httpd_ws_recv_frame(req, &ws_pkt, ws_pkt.len);
    if (ret != ESP_OK) return ret;
    buf[ws_pkt.len] = '\0';

    remote_cmd_t cmd;
    if (remote_parse_packet((const char *)buf, ws_pkt.len, &cmd) && s_on_cmd) {
        s_on_cmd(&cmd);
    }
    return ESP_OK;
}

int web_panel_start(web_cmd_callback_t on_cmd, web_status_json_cb_t get_status_json) {
    s_on_cmd = on_cmd;
    s_get_status = get_status_json;

    httpd_config_t cfg = HTTPD_DEFAULT_CONFIG();
    cfg.max_uri_handlers = 12;
    cfg.lru_purge_enable = true;

    if (httpd_start(&s_server, &cfg) != ESP_OK) {
        ESP_LOGE(TAG, "Failed to start HTTP server");
        return -1;
    }

    const httpd_uri_t uris[] = {
        { .uri = "/",                   .method = HTTP_GET,  .handler = handle_index },
        { .uri = "/style.css",          .method = HTTP_GET,  .handler = handle_css },
        { .uri = "/app.js",             .method = HTTP_GET,  .handler = handle_js },
        { .uri = "/api/status",         .method = HTTP_GET,  .handler = handle_api_status },
        { .uri = "/api/mode",           .method = HTTP_POST, .handler = handle_api_post_cmd },
        { .uri = "/api/pid",            .method = HTTP_POST, .handler = handle_api_post_cmd },
        { .uri = "/api/estop",          .method = HTTP_POST, .handler = handle_api_post_cmd },
        { .uri = "/api/odometry/reset", .method = HTTP_POST, .handler = handle_api_post_cmd },
        { .uri = "/ws",                 .method = HTTP_GET,  .handler = handle_ws, .is_websocket = true },
    };

    for (size_t i = 0; i < sizeof(uris) / sizeof(uris[0]); ++i) {
        httpd_register_uri_handler(s_server, &uris[i]);
    }

    ESP_LOGI(TAG, "Web Control Panel listening on http://192.168.4.1/");
    return 0;
}

void web_panel_broadcast_ws(const char *json_str, size_t len) {
    if (!s_server || !json_str || len == 0) return;

    int fds[8];
    size_t fds_count = 8;
    if (httpd_get_client_list(s_server, &fds_count, fds) != ESP_OK) return;

    httpd_ws_frame_t pkt;
    memset(&pkt, 0, sizeof(pkt));
    pkt.payload = (uint8_t *)json_str;
    pkt.len = len;
    pkt.type = HTTPD_WS_TYPE_TEXT;

    for (size_t i = 0; i < fds_count; ++i) {
        if (httpd_ws_get_fd_info(s_server, fds[i]) == HTTPD_WS_CLIENT_WEBSOCKET) {
            httpd_ws_send_frame_async(s_server, fds[i], &pkt);
        }
    }
}

void web_panel_stop(void) {
    if (s_server) {
        httpd_stop(s_server);
        s_server = NULL;
    }
}
