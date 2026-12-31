#ifndef WEB_SERVER_H
#define WEB_SERVER_H

#include "aquarium_ctrl.h"
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef aqua_err_t (*aqua_wifi_save_cb_t)(const char *ssid, const char *password);
typedef void (*aqua_config_saved_cb_t)(const aqua_config_t *cfg);

typedef struct {
    aqua_engine_t *engine;
    aqua_wifi_save_cb_t on_wifi_save;
    aqua_config_saved_cb_t on_config_saved;
} aqua_api_ctx_t;

typedef struct {
    int status_code;
    const char *content_type;
    size_t body_len;
} aqua_http_resp_t;

/* Platform-agnostic REST API dispatcher (shared by ESP-IDF httpd & host simulator) */
aqua_http_resp_t aqua_api_handle(aqua_api_ctx_t *ctx,
                                 const char *method,
                                 const char *path,
                                 const char *req_body,
                                 uint64_t now_ms,
                                 uint64_t epoch_s,
                                 uint64_t uptime_s,
                                 char *resp_buf,
                                 size_t resp_cap);

/* Start ESP-IDF esp_http_server on configured port */
aqua_err_t aqua_web_server_start(aqua_api_ctx_t *ctx, uint16_t port);

#ifdef __cplusplus
}
#endif

#endif /* WEB_SERVER_H */
