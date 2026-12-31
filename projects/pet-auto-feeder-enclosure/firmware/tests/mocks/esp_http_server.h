#ifndef MOCK_ESP_HTTP_SERVER_H
#define MOCK_ESP_HTTP_SERVER_H

#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>
#include <sys/types.h>
#include "esp_err.h"

typedef void *httpd_handle_t;

typedef enum {
    HTTP_GET = 1,
    HTTP_POST = 2,
    HTTP_DELETE = 3
} httpd_method_t;

typedef enum {
    HTTPD_400_BAD_REQUEST = 400,
    HTTPD_404_NOT_FOUND = 404,
    HTTPD_500_INTERNAL_SERVER_ERROR = 500
} httpd_err_code_t;

#define HTTPD_RESP_USE_STRLEN (-1)

typedef struct {
    const char *uri;
    size_t      content_len;
} httpd_req_t;

typedef esp_err_t (*httpd_uri_handler_t)(httpd_req_t *req);

typedef struct {
    const char         *uri;
    httpd_method_t      method;
    httpd_uri_handler_t handler;
    void               *user_ctx;
} httpd_uri_t;

typedef struct {
    uint16_t server_port;
    uint16_t max_uri_handlers;
    size_t   stack_size;
    bool     lru_purge_enable;
} httpd_config_t;

#define HTTPD_DEFAULT_CONFIG() { .server_port = 80, .max_uri_handlers = 8, .stack_size = 4096, .lru_purge_enable = false }

esp_err_t httpd_start(httpd_handle_t *handle, const httpd_config_t *cfg);
esp_err_t httpd_stop(httpd_handle_t handle);
esp_err_t httpd_register_uri_handler(httpd_handle_t handle, const httpd_uri_t *uri);
esp_err_t httpd_resp_set_status(httpd_req_t *req, const char *status);
esp_err_t httpd_resp_set_type(httpd_req_t *req, const char *type);
esp_err_t httpd_resp_set_hdr(httpd_req_t *req, const char *field, const char *value);
esp_err_t httpd_resp_send(httpd_req_t *req, const char *buf, ssize_t len);
esp_err_t httpd_resp_sendstr(httpd_req_t *req, const char *str);
esp_err_t httpd_resp_send_err(httpd_req_t *req, httpd_err_code_t err, const char *msg);
int       httpd_req_recv(httpd_req_t *req, char *buf, size_t len);
esp_err_t httpd_req_get_hdr_value_str(httpd_req_t *req, const char *field, char *val, size_t val_size);
esp_err_t httpd_req_get_url_query_str(httpd_req_t *req, char *buf, size_t buf_len);
esp_err_t httpd_query_key_value(const char *qry, const char *key, char *val, size_t val_size);

#endif
