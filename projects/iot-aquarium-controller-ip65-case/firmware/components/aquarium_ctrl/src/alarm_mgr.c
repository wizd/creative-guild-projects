#include "aquarium_ctrl.h"

#include <stdio.h>
#include <string.h>

#define ALARM_DEBOUNCE_TICKS 3U
#define ALARM_SLOT_COUNT     10U

static const struct {
    uint32_t flag;
    aqua_severity_t sev;
    const char *name;
    const char *desc;
} s_alarm_table[ALARM_SLOT_COUNT] = {
    { AQUA_ALARM_TEMP_HIGH,         AQUA_SEV_WARN,     "TEMP_HIGH",         "Water temperature above high threshold" },
    { AQUA_ALARM_TEMP_LOW,          AQUA_SEV_WARN,     "TEMP_LOW",          "Water temperature below low threshold" },
    { AQUA_ALARM_TEMP_CRITICAL,     AQUA_SEV_CRITICAL, "TEMP_CRITICAL",     "Critical over-temperature! Heater forced OFF" },
    { AQUA_ALARM_TEMP_SENSOR_FAULT, AQUA_SEV_CRITICAL, "TEMP_SENSOR_FAULT", "DS18B20 probe disconnected or CRC error" },
    { AQUA_ALARM_PH_HIGH,           AQUA_SEV_WARN,     "PH_HIGH",           "Water pH above upper threshold (alkaline)" },
    { AQUA_ALARM_PH_LOW,            AQUA_SEV_WARN,     "PH_LOW",            "Water pH below lower threshold (acidic)" },
    { AQUA_ALARM_PH_SENSOR_FAULT,   AQUA_SEV_WARN,     "PH_SENSOR_FAULT",   "pH probe open/short or out of valid range" },
    { AQUA_ALARM_PUMP_DRY_RUN,      AQUA_SEV_CRITICAL, "PUMP_DRY_RUN",      "Water pump dry-run or open-circuit (<min mA)" },
    { AQUA_ALARM_PUMP_OVERCURRENT,  AQUA_SEV_CRITICAL, "PUMP_OVERCURRENT",  "Water pump stall/overcurrent! Pump cut OFF" },
    { AQUA_ALARM_PUMP_STUCK_ON,     AQUA_SEV_CRITICAL, "PUMP_STUCK_ON",     "Pump current detected while relay OFF" },
};

const char *aqua_alarm_name(uint32_t flag)
{
    for (size_t i = 0; i < ALARM_SLOT_COUNT; ++i) {
        if (s_alarm_table[i].flag == flag) {
            return s_alarm_table[i].name;
        }
    }
    return "UNKNOWN";
}

static void push_alarm_event(aqua_alarm_state_t *st, uint64_t epoch_s,
                             uint32_t flag, aqua_severity_t sev,
                             bool active, const char *desc)
{
    aqua_alarm_event_t *ev = &st->log[st->log_head];
    ev->timestamp_s = epoch_s;
    ev->code = flag;
    ev->severity = sev;
    ev->active = active;
    snprintf(ev->message, sizeof(ev->message), "%s: %s",
             active ? "ACTIVE" : "CLEARED", desc);

    st->log_head = (st->log_head + 1U) % AQUA_ALARM_LOG_CAPACITY;
    if (st->log_count < AQUA_ALARM_LOG_CAPACITY) {
        st->log_count++;
    }
}

void aqua_alarm_step(aqua_alarm_state_t *st, const aqua_config_t *cfg,
                     float temp_c, bool temp_valid,
                     float ph, bool ph_valid,
                     aqua_pump_fault_t pump_fault,
                     uint64_t epoch_s)
{
    if (st == NULL || cfg == NULL) {
        return;
    }

    bool raw_cond[ALARM_SLOT_COUNT];
    raw_cond[0] = temp_valid && (temp_c > cfg->temp_alarm_hi_c);
    raw_cond[1] = temp_valid && (temp_c < cfg->temp_alarm_lo_c);
    raw_cond[2] = temp_valid && (temp_c >= cfg->temp_critical_max_c);
    raw_cond[3] = !temp_valid;
    raw_cond[4] = ph_valid && (ph > cfg->ph_alarm_hi);
    raw_cond[5] = ph_valid && (ph < cfg->ph_alarm_lo);
    raw_cond[6] = !ph_valid;
    raw_cond[7] = (pump_fault == AQUA_PUMP_FAULT_DRY_RUN);
    raw_cond[8] = (pump_fault == AQUA_PUMP_FAULT_OVERCURRENT);
    raw_cond[9] = (pump_fault == AQUA_PUMP_FAULT_STUCK_ON);

    for (size_t i = 0; i < ALARM_SLOT_COUNT; ++i) {
        uint32_t flag = s_alarm_table[i].flag;
        bool was_active = (st->active_mask & flag) != 0U;

        /* Critical safety faults (overtemp, pump overcurrent) latch immediately */
        uint8_t needed = (flag == AQUA_ALARM_TEMP_CRITICAL ||
                          flag == AQUA_ALARM_PUMP_OVERCURRENT) ? 1U : ALARM_DEBOUNCE_TICKS;

        if (raw_cond[i]) {
            if (st->debounce_counts[i] < needed) {
                st->debounce_counts[i]++;
            }
            if (st->debounce_counts[i] >= needed && !was_active) {
                st->active_mask |= flag;
                st->acknowledged_mask &= ~flag;
                push_alarm_event(st, epoch_s, flag, s_alarm_table[i].sev,
                                 true, s_alarm_table[i].desc);
            }
        } else {
            st->debounce_counts[i] = 0U;
            if (was_active) {
                st->active_mask &= ~flag;
                st->acknowledged_mask &= ~flag;
                push_alarm_event(st, epoch_s, flag, AQUA_SEV_INFO,
                                 false, s_alarm_table[i].desc);
            }
        }
    }

    /* Drive hardware alarm LED6 & piezo buzzer */
    bool any_active = (st->active_mask != 0U);
    bool any_unacked = ((st->active_mask & ~st->acknowledged_mask) != 0U);
    aqua_hal_set_status_led(AQUA_LED_ALARM, any_active);
    aqua_hal_set_buzzer(cfg->buzzer_enabled && any_unacked);
}

void aqua_alarm_acknowledge(aqua_alarm_state_t *st)
{
    if (st == NULL) {
        return;
    }
    st->acknowledged_mask = st->active_mask;
    aqua_hal_set_buzzer(false);
}
