#include "web_server.h"

#ifndef GROW02_HOST_TEST

#include <stdlib.h>
#include <string.h>
#include "esp_http_server.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"

static const char *TAG = "web_server";

/* Embedded static assets declared via main/CMakeLists.txt EMBED_TXTFILES */
extern const char index_html_start[] asm("_binary_index_html_start");
extern const char index_html_end[]   asm("_binary_index_html_end");
extern const char style_css_start[]  asm("_binary_style_css_start");
extern const char style_css_end[]    asm("_binary_style_css_end");
extern const char app_js_start[]     asm("_binary_app_js_start");
extern const char app_js_end[]       asm("_binary_app_js_end");

static httpd_handle_t s_httpd = NULL;
static irrigation_ctx_t *s_ctx = NULL;
static api_callbacks_t s_cbs = {0};
static SemaphoreHandle_t s_api_mutex = NULL;

static const char *status_str(int code) {
    switch (code) {
        case 200: return "200 OK";
        case 400: return "400 Bad Request";
        case 404: return "404 Not Found";
        case 409: return "409 Conflict";
        default:  return "500 Internal Server Error";
    }
}

static esp_err_t serve_static(httpd_req_t *req, const char *start, const char *end, const char *mime) {
    size_t len = (size_t)(end - start);
    if (len > 0 && start[len - 1] == '\0') len--;
    httpd_resp_set_type(req, mime);
    httpd_resp_set_hdr(req, "Cache-Control", "no-cache");
    return httpd_resp_send(req, start, (ssize_t)len);
}

static esp_err_t handle_index(httpd_req_t *req) {
    return serve_static(req, index_html_start, index_html_end, "text/html; charset=utf-8");
}

static esp_err_t handle_css(httpd_req_t *req) {
    return serve_static(req, style_css_start, style_css_end, "text/css; charset=utf-8");
}

static esp_err_t handle_js(httpd_req_t *req) {
    return serve_static(req, app_js_start, app_js_end, "application/javascript; charset=utf-8");
}

static esp_err_t handle_api(httpd_req_t *req) {
    const char *method = "GET";
    if (req->method == HTTP_POST) method = "POST";
    else if (req->method == HTTP_PUT) method = "PUT";
    else if (req->method == HTTP_DELETE) method = "DELETE";

    char path[128];
    snprintf(path, sizeof(path), "%s", req->uri);
    char *q = strchr(path, '?');
    if (q) *q = '\0';

    char *body = NULL;
    if (req->content_len > 0 && req->content_len <= 4096) {
        body = calloc(1, (size_t)req->content_len + 1u);
        if (body) {
            int received = 0;
            while (received < (int)req->content_len) {
                int r = httpd_req_recv(req, body + received, (size_t)(req->content_len - received));
                if (r <= 0) break;
                received += r;
            }
        }
    }

    api_response_t resp = { .status_code = 500, .json_body = NULL };
    if (s_api_mutex && xSemaphoreTake(s_api_mutex, pdMS_TO_TICKS(3000)) == pdTRUE) {
        resp = api_router_dispatch(s_ctx, method, path, body, &s_cbs);
        xSemaphoreGive(s_api_mutex);
    }

    free(body);
    httpd_resp_set_status(req, status_str(resp.status_code));
    httpd_resp_set_type(req, "application/json; charset=utf-8");
    httpd_resp_set_hdr(req, "Cache-Control", "no-store");
    esp_err_t err = httpd_resp_sendstr(req, resp.json_body ? resp.json_body : "{\"ok\":false}");
    free(resp.json_body);
    return err;
}

bool web_server_start(irrigation_ctx_t *ctx, const api_callbacks_t *cbs) {
    if (s_httpd) return true;
    s_ctx = ctx;
    if (cbs) s_cbs = *cbs;
    if (!s_api_mutex) s_api_mutex = xSemaphoreCreateMutex();

    httpd_config_t cfg = HTTPD_DEFAULT_CONFIG();
    cfg.uri_match_fn = httpd_uri_match_wildcard;
    cfg.max_uri_handlers = 12;
    cfg.stack_size = 6144;

    if (httpd_start(&s_httpd, &cfg) != ESP_OK) {
        ESP_LOGE(TAG, "httpd_start failed");
        return false;
    }

    const httpd_uri_t routes[] = {
        { .uri = "/",           .method = HTTP_GET,    .handler = handle_index },
        { .uri = "/style.css",  .method = HTTP_GET,    .handler = handle_css   },
        { .uri = "/app.js",     .method = HTTP_GET,    .handler = handle_js    },
        { .uri = "/api/*",      .method = HTTP_GET,    .handler = handle_api   },
        { .uri = "/api/*",      .method = HTTP_POST,   .handler = handle_api   },
        { .uri = "/api/*",      .method = HTTP_PUT,    .handler = handle_api   },
        { .uri = "/api/*",      .method = HTTP_DELETE, .handler = handle_api   },
    };
    for (size_t i = 0; i < sizeof(routes) / sizeof(routes[0]); i++) {
        httpd_register_uri_handler(s_httpd, &routes[i]);
    }
    ESP_LOGI(TAG, "HTTP Web Control Panel started on port %d", cfg.server_port);
    return true;
}

void web_server_stop(void) {
    if (!s_httpd) return;
    httpd_stop(s_httpd);
    s_httpd = NULL;
}

#endif
