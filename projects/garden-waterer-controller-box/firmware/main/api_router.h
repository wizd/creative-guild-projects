#pragma once

#include <stdbool.h>
#include <stdint.h>
#include "irrigation_engine.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    void (*on_sample_now)(irrigation_ctx_t *ctx);
    void (*on_wifi_reconfig)(irrigation_ctx_t *ctx);
    void (*on_http_activity)(irrigation_ctx_t *ctx);
} api_callbacks_t;

typedef struct {
    int status_code;
    char *json_body; /* Heap-allocated; caller must free() */
} api_response_t;

/* Pure C REST API router shared between ESP-IDF esp_http_server and host simulator */
api_response_t api_router_dispatch(irrigation_ctx_t *ctx,
                                   const char *method,
                                   const char *path,
                                   const char *req_body,
                                   const api_callbacks_t *cbs);

#ifdef __cplusplus
}
#endif
