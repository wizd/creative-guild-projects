#include "fmlink_core.h"

#include <stddef.h>

/* 12V Automotive thresholds (mV) */
#define BATT_12V_CRITICAL_MV   11200U
#define BATT_12V_LOW_ALARM_MV  11800U
#define BATT_12V_CHARGING_MV   12860U
#define BATT_12V_OVERVOLT_MV   14800U

/* 24V Commercial truck thresholds (mV) */
#define BATT_24V_CRITICAL_MV   22400U
#define BATT_24V_LOW_ALARM_MV  23600U
#define BATT_24V_CHARGING_MV   25710U
#define BATT_24V_OVERVOLT_MV   29600U

/* Hysteresis thresholds for 12V <-> 24V system auto-detection */
#define SYS_SWITCH_TO_24V_MV   18000U
#define SYS_SWITCH_TO_12V_MV   16500U

void fmlink_batt_init(fmlink_batt_monitor_t *mon) {
    if (mon == NULL) {
        return;
    }
    mon->r_top_ohm = 100000U;
    mon->r_bot_ohm = 10000U;
    mon->filtered_mv = 12600U;
    mon->initialized = false;
    mon->system_voltage = FMLINK_BATT_12V;
    mon->state = BATT_STATE_NORMAL_STATIC;
    mon->alarm_active = false;
}

uint32_t fmlink_batt_adc_mv_to_vbat_mv(uint32_t adc_mv, uint32_t r_top_ohm, uint32_t r_bot_ohm) {
    if (r_bot_ohm == 0U) {
        return 0U;
    }
    uint64_t num = (uint64_t)adc_mv * (uint64_t)(r_top_ohm + r_bot_ohm);
    return (uint32_t)((num + (r_bot_ohm / 2U)) / r_bot_ohm);
}

fmlink_batt_state_t fmlink_batt_classify(uint32_t vbat_mv, fmlink_batt_system_t sys_v, bool *alarm_out) {
    uint32_t crit = (sys_v == FMLINK_BATT_24V) ? BATT_24V_CRITICAL_MV : BATT_12V_CRITICAL_MV;
    uint32_t low = (sys_v == FMLINK_BATT_24V) ? BATT_24V_LOW_ALARM_MV : BATT_12V_LOW_ALARM_MV;
    uint32_t chg = (sys_v == FMLINK_BATT_24V) ? BATT_24V_CHARGING_MV : BATT_12V_CHARGING_MV;
    uint32_t ov = (sys_v == FMLINK_BATT_24V) ? BATT_24V_OVERVOLT_MV : BATT_12V_OVERVOLT_MV;

    fmlink_batt_state_t st;
    bool alarm = false;

    if (vbat_mv < crit) {
        st = BATT_STATE_CRITICAL_LOW;
        alarm = true;
    } else if (vbat_mv < low) {
        st = BATT_STATE_LOW_ALARM;
        alarm = true;
    } else if (vbat_mv < chg) {
        st = BATT_STATE_NORMAL_STATIC;
        alarm = false;
    } else if (vbat_mv <= ov) {
        st = BATT_STATE_CHARGING_OK;
        alarm = false;
    } else {
        st = BATT_STATE_OVERVOLT_ALARM;
        alarm = true;
    }

    if (alarm_out != NULL) {
        *alarm_out = alarm;
    }
    return st;
}

fmlink_batt_state_t fmlink_batt_update(fmlink_batt_monitor_t *mon, uint32_t raw_vbat_mv) {
    if (mon == NULL) {
        return BATT_STATE_CRITICAL_LOW;
    }
    if (!mon->initialized) {
        mon->filtered_mv = raw_vbat_mv;
        mon->initialized = true;
        mon->system_voltage = (raw_vbat_mv >= SYS_SWITCH_TO_24V_MV) ? FMLINK_BATT_24V : FMLINK_BATT_12V;
    } else {
        /* EMA alpha = 0.25 (3/4 old + 1/4 new) to reject starter/alternator ripple */
        mon->filtered_mv = (mon->filtered_mv * 3U + raw_vbat_mv + 2U) / 4U;
        if (mon->system_voltage == FMLINK_BATT_12V && mon->filtered_mv >= SYS_SWITCH_TO_24V_MV) {
            mon->system_voltage = FMLINK_BATT_24V;
        } else if (mon->system_voltage == FMLINK_BATT_24V && mon->filtered_mv <= SYS_SWITCH_TO_12V_MV) {
            mon->system_voltage = FMLINK_BATT_12V;
        }
    }
    mon->state = fmlink_batt_classify(mon->filtered_mv, mon->system_voltage, &mon->alarm_active);
    return mon->state;
}

const char *fmlink_batt_state_name(fmlink_batt_state_t state) {
    switch (state) {
        case BATT_STATE_CRITICAL_LOW:  return "CRITICAL_LOW";
        case BATT_STATE_LOW_ALARM:     return "LOW_ALARM";
        case BATT_STATE_NORMAL_STATIC: return "NORMAL_STATIC";
        case BATT_STATE_CHARGING_OK:   return "CHARGING_OK";
        case BATT_STATE_OVERVOLT_ALARM:return "OVERVOLT_ALARM";
        default:                       return "UNKNOWN";
    }
}
