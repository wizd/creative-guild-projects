#pragma once

#include <stdbool.h>
#include <stdint.h>
#include "irrigation_engine.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    WAKE_POWER_ON = 0,
    WAKE_TIMER = 1,
    WAKE_BUTTON = 2,
    WAKE_OTHER = 3
} grow02_wake_cause_t;

grow02_wake_cause_t power_mgr_get_wake_cause(void);
const char *power_mgr_wake_cause_str(grow02_wake_cause_t cause);
void power_mgr_init_button(void);
bool power_mgr_button_is_pressed(void);
void power_mgr_extend_stay_awake(irrigation_ctx_t *ctx, uint32_t extra_sec, uint32_t uptime_sec);
bool power_mgr_should_enter_deep_sleep(const irrigation_ctx_t *ctx, uint32_t uptime_sec);
uint32_t power_mgr_compute_sleep_sec(const irrigation_ctx_t *ctx, int64_t now_epoch);
void power_mgr_enter_deep_sleep(uint32_t sleep_sec);

#ifdef __cplusplus
}
#endif
