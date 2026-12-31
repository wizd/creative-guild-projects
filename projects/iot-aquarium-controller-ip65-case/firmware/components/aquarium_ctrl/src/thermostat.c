#include "aquarium_ctrl.h"

void aqua_thermostat_step(aqua_thermostat_state_t *st, const aqua_config_t *cfg,
                          float temp_c, bool temp_valid, uint64_t now_ms)
{
    if (st == NULL || cfg == NULL) {
        return;
    }

    /* 1. Hard safety interlocks always take priority, even over manual override */
    if (!temp_valid) {
        st->heater_on = false;
        st->safety_cutoff = true;
        aqua_hal_set_heater_relay(false);
        return;
    }
    if (temp_c >= cfg->temp_critical_max_c) {
        st->heater_on = false;
        st->safety_cutoff = true;
        st->last_switch_ms = now_ms;
        aqua_hal_set_heater_relay(false);
        return;
    }
    st->safety_cutoff = false;

    /* 2. Manual overrides (still protected by hard safety cutoff above) */
    if (cfg->heater_override == AQUA_OVERRIDE_FORCE_OFF) {
        if (st->heater_on) {
            st->heater_on = false;
            st->last_switch_ms = now_ms;
        }
        aqua_hal_set_heater_relay(false);
        return;
    }
    if (cfg->heater_override == AQUA_OVERRIDE_FORCE_ON) {
        if (!st->heater_on) {
            st->heater_on = true;
            st->last_switch_ms = now_ms;
        }
        aqua_hal_set_heater_relay(true);
        return;
    }

    /* 3. Hysteresis bang-bang control with anti-short-cycling dwell timer */
    float hyst = (cfg->temp_hysteresis_c < 0.1f) ? 0.1f : cfg->temp_hysteresis_c;
    float on_thresh = cfg->temp_target_c - hyst;
    float off_thresh = cfg->temp_target_c + hyst;

    uint64_t elapsed_s = (now_ms >= st->last_switch_ms) ? ((now_ms - st->last_switch_ms) / 1000ULL) : 0ULL;
    bool first_decision = (st->last_switch_ms == 0ULL);

    if (!st->heater_on) {
        if (temp_c <= on_thresh && (first_decision || elapsed_s >= cfg->heater_min_off_s)) {
            st->heater_on = true;
            st->last_switch_ms = now_ms;
        }
    } else {
        if (temp_c >= off_thresh && (first_decision || elapsed_s >= cfg->heater_min_on_s)) {
            st->heater_on = false;
            st->last_switch_ms = now_ms;
        }
    }

    aqua_hal_set_heater_relay(st->heater_on);
}
