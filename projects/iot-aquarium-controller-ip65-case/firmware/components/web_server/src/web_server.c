#include "web_server.h"
#include "wifi_ntp.h"

#include "esp_http_server.h"
#include "esp_log.h"

#include <stdlib.h>
#include <string.h>

static const char *TAG = "aqua_httpd";
static aqua_api_ctx_t *s_api_ctx = NULL;

#define HTTP_RESP_BUF_SIZE  49152U
#define HTTP_REQ_BODY_MAX   2048U

static esp_err_t universal_handler(httpd_req_t *req)
{
    if (s_api_ctx == NULL) {
        httpd_resp_send_500(req);
        return ESP_FAIL;
    }

    char *resp_buf = (char *)malloc(HTTP_RESP_BUF_SIZE);
    if (resp_buf == NULL) {
        httpd_resp_send_500(req);
        return ESP_ERR_NO_MEM;
    }

    char req_body[HTTP_REQ_BODY_MAX];
    req_body[0] = '\0';
    if (req->method == HTTP_POST && req->content_len > 0) {
        size_t to_read = ((size_t)req->content_len < sizeof(req_body) - 1U)
                         ? (size_t)req->content_len
                         : (sizeof(req_body) - 1U);
        int received = httpd_req_recv(req, req_body, to_read);
        if (received > 0) {
            req_body[received] = '\0';
        }
    }

    const char *method_str = (req->method == HTTP_POST) ? "POST" : "GET";
    uint64_t now_ms = aqua_hal_uptime_ms();
    uint64_t epoch_s = 0;
    (void)aqua_wifi_get_localtime(&epoch_s, NULL, NULL);

    aqua_http_resp_t r = aqua_api_handle(
        s_api_ctx, method_str, req->uri, req_body,
        now_ms, epoch_s, now_ms / 1000ULL,
        resp_buf, HTTP_RESP_BUF_SIZE);

    if (r.status_code == 400) {
        httpd_resp_set_status(req, "400 Bad Request");
    } else if (r.status_code == 404) {
        httpd_resp_set_status(req, "404 Not Found");
    } else if (r.status_code >= 500) {
        httpd_resp_set_status(req, "500 Internal Server Error");
    } else {
        httpd_resp_set_status(req, "200 OK");
    }

    httpd_resp_set_type(req, r.content_type);
    httpd_resp_set_hdr(req, "Cache-Control", "no-store");
    esp_err_t res = httpd_resp_send(req, resp_buf, (ssize_t)r.body_len);
    free(resp_buf);
    return res;
}

aqua_err_t aqua_web_server_start(aqua_api_ctx_t *ctx, uint16_t port)
{
    if (ctx == NULL || ctx->engine == NULL) {
        return AQUA_ERR_INVALID_ARG;
    }
    s_api_ctx = ctx;

    httpd_config_t cfg = HTTPD_DEFAULT_CONFIG();
    cfg.server_port = port;
    cfg.uri_match_fn = httpd_uri_match_wildcard;
    cfg.max_uri_handlers = 8;
    cfg.stack_size = 8192;

    httpd_handle_t server = NULL;
    if (httpd_start(&server, &cfg) != ESP_OK) {
        ESP_LOGE(TAG, "Failed to start HTTP server on port %u", (unsigned)port);
        return AQUA_ERR_HW;
    }

    static const httpd_uri_t get_all = {
        .uri = "/*",
        .method = HTTP_GET,
        .handler = universal_handler,
        .user_ctx = NULL
    };
    static const httpd_uri_t post_all = {
        .uri = "/*",
        .method = HTTP_POST,
        .handler = universal_handler,
        .user_ctx = NULL
    };
    httpd_register_uri_handler(server, &get_all);
    httpd_register_uri_handler(server, &post_all);

    ESP_LOGI(TAG, "Web Dashboard & REST API running on port %u", (unsigned)port);
    return AQUA_OK;
}
