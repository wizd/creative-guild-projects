#pragma once

#include <stdbool.h>
#include <stdint.h>
#include "garden_types.h"

#ifdef __cplusplus
extern "C" {
#endif

void ntp_sync_apply_timezone(const char *tz);
bool ntp_sync_start_and_wait(const garden_config_t *cfg, uint32_t timeout_ms);
bool ntp_sync_is_time_valid(void);
int64_t ntp_sync_get_epoch(void);
bool ntp_sync_needs_resync(uint32_t sync_interval_sec);

#ifdef __cplusplus
}
#endif
