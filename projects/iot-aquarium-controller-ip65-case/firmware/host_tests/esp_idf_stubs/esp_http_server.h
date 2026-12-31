#ifndef ESP_HTTP_SERVER_H_STUB
#define ESP_HTTP_SERVER_H_STUB
#include "esp_err.h"
#include <sys/types.h>
typedef void *httpd_handle_t;
typedef enum { HTTP_GET = 1, HTTP_POST = 3 } httpd_method_t;
typedef struct {
    int method;
    char uri[512];
    size_t content_len;
} httpd_req_t;
typedef esp_err_t (*httpd_uri_handler_t)(httpd_req_t *r);
typedef struct {
    const char *uri;
    httpd_method_t method;
    httpd_uri_handler_t handler;
    void *user_ctx;
} httpd_uri_t;
typedef bool (*httpd_uri_match_func_t)(const char *, const char *, size_t);
typedef struct {
    uint16_t server_port;
    httpd_uri_match_func_t uri_match_fn;
    uint16_t max_uri_handlers;
    size_t stack_size;
} httpd_config_t;
#define HTTPD_DEFAULT_CONFIG() { 80, NULL, 8, 4096 }
bool httpd_uri_match_wildcard(const char *a, const char *b, size_t c);
esp_err_t httpd_start(httpd_handle_t *h, const httpd_config_t *cfg);
esp_err_t httpd_register_uri_handler(httpd_handle_t h, const httpd_uri_t *u);
int httpd_req_recv(httpd_req_t *r, char *buf, size_t len);
esp_err_t httpd_resp_set_status(httpd_req_t *r, const char *status);
esp_err_t httpd_resp_set_type(httpd_req_t *r, const char *type);
esp_err_t httpd_resp_set_hdr(httpd_req_t *r, const char *field, const char *val);
esp_err_t httpd_resp_send(httpd_req_t *r, const char *buf, ssize_t len);
esp_err_t httpd_resp_send_500(httpd_req_t *r);
#endif
