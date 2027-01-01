#include "aquaguard_power.h"

uint8_t ag_battery_mv_to_pct(uint16_t mv, ag_battery_type_t type) {
    uint16_t v_min;
    uint16_t v_max;
    if (type == AG_BAT_1X_14500_LION) {
        v_min = 3200U;
        v_max = 4200U;
    } else {
        /* 2x AAA alkaline series: 1.0 V/cell cutoff to 1.55 V/cell fresh */
        v_min = 2000U;
        v_max = 3100U;
    }
    if (mv <= v_min) {
        return 0U;
    }
    if (mv >= v_max) {
        return 100U;
    }
    uint32_t span = (uint32_t)(v_max - v_min);
    uint32_t delta = (uint32_t)(mv - v_min);
    return (uint8_t)((delta * 100U + span / 2U) / span);
}

bool ag_battery_is_low(uint16_t mv, ag_battery_type_t type) {
    uint8_t pct = ag_battery_mv_to_pct(mv, type);
    if (type == AG_BAT_1X_14500_LION) {
        return (pct <= 20U) || (mv < 3450U);
    }
    return (pct <= 20U) || (mv < 2300U);
}

double ag_power_avg_current_ua(const ag_power_budget_t *budget, uint32_t heartbeat_interval_sec) {
    if (!budget || heartbeat_interval_sec == 0U) {
        return 0.0;
    }
    double active_s = budget->heartbeat_duration_s;
    double period_s = (double)heartbeat_interval_sec;
    if (active_s > period_s) {
        active_s = period_s;
    }
    double sleep_s = period_s - active_s;
    double active_ua = budget->heartbeat_ma * 1000.0;
    return (budget->standby_ua * sleep_s + active_ua * active_s) / period_s;
}

double ag_power_estimated_days(const ag_power_budget_t *budget, uint32_t heartbeat_interval_sec) {
    double avg_ua = ag_power_avg_current_ua(budget, heartbeat_interval_sec);
    if (avg_ua <= 0.0) {
        return 0.0;
    }
    double usable_uah = budget->battery_mah * 1000.0 * budget->usable_fraction;
    double hours = usable_uah / avg_ua;
    return hours / 24.0;
}
