#include "aquarium_ctrl.h"

#define PUMP_FAULT_DEBOUNCE_TICKS 3U

void aqua_pump_step(aqua_pump_state_t *st, const aqua_config_t *cfg,
                    float current_ma, uint64_t now_ms)
{
    if (st == NULL || cfg == NULL) {
        return;
    }

    st->current_ma = current_ma;

    /* Determine desired relay state */
    bool desired_on = cfg->pump_enabled;
    if (cfg->pump_override == AQUA_OVERRIDE_FORCE_OFF) {
        desired_on = false;
    } else if (cfg->pump_override == AQUA_OVERRIDE_FORCE_ON) {
        desired_on = true;
    } else if (st->feed_pause_until_ms > now_ms) {
        desired_on = false;
    }

    /* Hard overcurrent latch protection: cut pump immediately on sustained stall */
    if (st->fault == AQUA_PUMP_FAULT_OVERCURRENT && cfg->pump_override != AQUA_OVERRIDE_FORCE_ON) {
        desired_on = false;
    }

    if (desired_on && !st->pump_on) {
        st->turned_on_ms = now_ms;
    }
    st->pump_on = desired_on;
    aqua_hal_set_pump_relay(st->pump_on);

    /* Current-based fault monitoring (INA180A1 20V/V * 0.05 Ohm = 1.0 mV/mA) */
    aqua_pump_fault_t detected = AQUA_PUMP_OK;
    if (st->pump_on) {
        uint64_t run_s = (now_ms >= st->turned_on_ms) ? ((now_ms - st->turned_on_ms) / 1000ULL) : 0ULL;
        if (run_s >= cfg->pump_startup_grace_s) {
            if (current_ma > cfg->pump_max_ma) {
                detected = AQUA_PUMP_FAULT_OVERCURRENT;
            } else if (current_ma < cfg->pump_min_ma) {
                detected = AQUA_PUMP_FAULT_DRY_RUN;
            }
        }
    } else {
        if (current_ma > cfg->pump_off_leak_ma) {
            detected = AQUA_PUMP_FAULT_STUCK_ON;
        }
    }

    if (detected != AQUA_PUMP_OK) {
        if (st->fault_debounce < PUMP_FAULT_DEBOUNCE_TICKS) {
            st->fault_debounce++;
        }
        if (st->fault_debounce >= PUMP_FAULT_DEBOUNCE_TICKS) {
            st->fault = detected;
            if (st->fault == AQUA_PUMP_FAULT_OVERCURRENT) {
                st->pump_on = false;
                aqua_hal_set_pump_relay(false);
            }
        }
    } else {
        /* Clear transient dry-run/stuck-on if reading recovers; overcurrent requires user/override clear or normal off current */
        if (st->fault != AQUA_PUMP_FAULT_OVERCURRENT || cfg->pump_override == AQUA_OVERRIDE_FORCE_OFF) {
            st->fault_debounce = 0;
            st->fault = AQUA_PUMP_OK;
        }
    }
}
