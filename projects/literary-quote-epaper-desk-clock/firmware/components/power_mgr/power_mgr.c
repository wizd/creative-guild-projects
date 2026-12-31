#include "power_mgr.h"

uint8_t qc_battery_mv_to_pct(uint16_t mv) {
    /* Piecewise linear LiPo 1S discharge curve (3.30V = 0%, 4.20V = 100%) */
    static const uint16_t v_tbl[6] = {3300, 3550, 3700, 3850, 4050, 4200};
    static const uint8_t  p_tbl[6] = {0,    10,   30,   60,   88,   100};

    if (mv <= v_tbl[0]) return 0;
    if (mv >= v_tbl[5]) return 100;
    for (int i = 0; i < 5; ++i) {
        if (mv <= v_tbl[i + 1]) {
            uint32_t num = (uint32_t)(mv - v_tbl[i]) * (uint32_t)(p_tbl[i + 1] - p_tbl[i]);
            uint32_t den = (uint32_t)(v_tbl[i + 1] - v_tbl[i]);
            return (uint8_t)(p_tbl[i] + num / den);
        }
    }
    return 100;
}

static bool in_quiet_window(uint8_t hour, uint8_t start_h, uint8_t end_h) {
    if (start_h == end_h) return false;
    if (start_h < end_h) {
        return hour >= start_h && hour < end_h;
    }
    return hour >= start_h || hour < end_h;
}

uint32_t qc_next_sleep_seconds(uint8_t hour, uint8_t minute, uint8_t second, const qc_power_policy_t *policy) {
    if (second >= 60) second = 0;
    if (policy && policy->quiet_hours_enabled && in_quiet_window(hour, policy->quiet_start_hour, policy->quiet_end_hour)) {
        int cur_sec = (int)hour * 3600 + (int)minute * 60 + (int)second;
        int end_sec = (int)policy->quiet_end_hour * 3600;
        int diff = end_sec - cur_sec;
        if (diff <= 0) diff += 86400;
        return (uint32_t)diff;
    }
    /* Standard 1-minute cadence aligned to the top of the next minute */
    uint32_t rem = 60u - (uint32_t)second;
    return (rem == 0) ? 60u : rem;
}

bool qc_needs_full_refresh(uint32_t partial_count, bool cold_boot, bool manual_request, const qc_power_policy_t *policy) {
    if (cold_boot || manual_request) return true;
    uint8_t limit = (policy && policy->full_refresh_every > 0) ? policy->full_refresh_every : 60u;
    return partial_count >= limit;
}

float qc_estimate_battery_days(uint16_t capacity_mah, bool quiet_hours_enabled) {
    /* Conservative hardware model:
     *   - Usable capacity: 85% of nominal (e.g., 1700 mAh for 2000 mAh cell)
     *   - Deep sleep current (ESP32-C3 + XC6220 LDO + DS3231): 0.060 mA
     *   - Partial refresh wake: 2.2 s @ 55 mA -> 2.017 mA avg during active hours
     *   - Hourly full refresh overhead: 3.2 s @ 55 mA -> 0.049 mA avg
     *   - Daily NTP WiFi sync: 6.0 s @ 120 mA -> 0.008 mA avg
     */
    float usable_mah = (float)capacity_mah * 0.85f;
    float active_frac = quiet_hours_enabled ? (18.0f / 24.0f) : 1.0f;
    float avg_ma = 0.060f + active_frac * (2.017f + 0.049f) + 0.008f;
    return (usable_mah / avg_ma) / 24.0f;
}
