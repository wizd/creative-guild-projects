#pragma once

#include <stdbool.h>
#include "api_router.h"
#include "irrigation_engine.h"

#ifdef __cplusplus
extern "C" {
#endif

bool web_server_start(irrigation_ctx_t *ctx, const api_callbacks_t *cbs);
void web_server_stop(void);

#ifdef __cplusplus
}
#endif
