#ifndef QUOTECLOCK_POWER_MGR_H
#define QUOTECLOCK_POWER_MGR_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    bool quiet_hours_enabled;
    uint8_t quiet_start_hour;   /* e.g., 0 (00:00) */
    uint8_t quiet_end_hour;     /* e.g., 6 (06:00) */
    uint8_t full_refresh_every; /* e.g., 60 partial wakes between full ghosting cleanups */
} qc_power_policy_t;

/* Convert 1S LiPo voltage in millivolts (3300..4200 mV) to SOC percent (0..100). */
uint8_t qc_battery_mv_to_pct(uint16_t mv);

/* Compute deep-sleep seconds until the next display update (respecting quiet hours). */
uint32_t qc_next_sleep_seconds(uint8_t hour, uint8_t minute, uint8_t second, const qc_power_policy_t *policy);

/* Decide whether current wake requires a full E-Paper waveform refresh to clear ghosting. */
bool qc_needs_full_refresh(uint32_t partial_count, bool cold_boot, bool manual_request, const qc_power_policy_t *policy);

/* Estimate battery runtime in days for a 1S LiPo cell given policy and wake timing. */
float qc_estimate_battery_days(uint16_t capacity_mah, bool quiet_hours_enabled);

#ifdef __cplusplus
}
#endif

#endif /* QUOTECLOCK_POWER_MGR_H */
