#include "mailguard_dock_fsm.h"

#include <string.h>

static void set_flag_target(mg_dock_state_t *st, bool raised) {
    int16_t next_angle = raised ? MG_FLAG_ANGLE_RAISED_DEG : MG_FLAG_ANGLE_LOWERED_DEG;
    st->flag_raised = raised;
    if (st->target_angle_deg != next_angle || st->current_angle_deg != next_angle) {
        st->target_angle_deg = next_angle;
        st->servo_power_on = true;
        st->servo_active_ms = 0u;
    }
}

void mg_dock_init(mg_dock_state_t *st) {
    if (!st) return;
    memset(st, 0, sizeof(*st));
    st->flag_raised = false;
    st->target_angle_deg = MG_FLAG_ANGLE_LOWERED_DEG;
    st->current_angle_deg = MG_FLAG_ANGLE_LOWERED_DEG;
    st->servo_power_on = false;
}

void mg_dock_on_event(mg_dock_state_t *st, const mg_telemetry_t *evt) {
    if (!st || !evt) return;
    if (evt->flags & MG_FLAG_LOW_BATTERY) {
        st->low_battery_warn = true;
    } else if (evt->event_type == MG_EVT_HEARTBEAT && evt->battery_mv > 2500u) {
        st->low_battery_warn = false;
    }

    switch (evt->event_type) {
        case MG_EVT_DELIVERY:
            st->parcel_count += 1u;
            set_flag_target(st, true);
            break;
        case MG_EVT_PICKUP:
        case MG_EVT_RESET:
            st->parcel_count = 0u;
            set_flag_target(st, false);
            st->green_confirm_ms = MG_GREEN_CONFIRM_MS;
            break;
        case MG_EVT_LOW_BATTERY:
            st->low_battery_warn = true;
            break;
        default:
            break;
    }
}

void mg_dock_remote_reset(mg_dock_state_t *st) {
    if (!st) return;
    st->parcel_count = 0u;
    set_flag_target(st, false);
    st->green_confirm_ms = MG_GREEN_CONFIRM_MS;
}

static uint8_t compute_breathing_duty(uint32_t phase_ms, uint32_t period_ms) {
    uint32_t p = phase_ms % period_ms;
    uint32_t half = period_ms / 2u;
    uint32_t ramp = (p < half) ? p : (period_ms - p);
    /* Smooth 24..255 warm-white breathing floor so amber slot never fully blacks out */
    return (uint8_t)(24u + (ramp * 231u) / half);
}

mg_dock_action_t mg_dock_tick(mg_dock_state_t *st, uint32_t dt_ms, bool btn_raw_pressed) {
    if (!st) return MG_DOCK_ACT_NONE;
    mg_dock_action_t action = MG_DOCK_ACT_NONE;
    st->phase_ms += dt_ms;

    /* 1. Mechanical top reset button handling */
    if (btn_raw_pressed) {
        st->btn_hold_ms += dt_ms;
        if (!st->btn_long_fired && st->btn_hold_ms >= MG_BTN_LONG_PRESS_MS) {
            st->btn_long_fired = true;
            /* Self-test sweeps flag up briefly */
            set_flag_target(st, !st->flag_raised);
            action = MG_DOCK_ACT_SELF_TEST;
        }
    } else {
        if (st->btn_prev_raw && !st->btn_long_fired && st->btn_hold_ms >= MG_BTN_DEBOUNCE_MS) {
            mg_dock_remote_reset(st);
            action = MG_DOCK_ACT_ACK_RESET;
        }
        st->btn_hold_ms = 0u;
        st->btn_long_fired = false;
    }
    st->btn_prev_raw = btn_raw_pressed;

    /* 2. Stepped servo ramp (~150 deg/sec -> 15 deg per 100ms) + MOSFET power-gate cutoff */
    if (st->servo_power_on) {
        int16_t max_step = (int16_t)((dt_ms * 150u) / 1000u);
        if (max_step < 1) max_step = 1;
        if (st->current_angle_deg < st->target_angle_deg) {
            st->current_angle_deg += max_step;
            if (st->current_angle_deg > st->target_angle_deg) {
                st->current_angle_deg = st->target_angle_deg;
            }
        } else if (st->current_angle_deg > st->target_angle_deg) {
            st->current_angle_deg -= max_step;
            if (st->current_angle_deg < st->target_angle_deg) {
                st->current_angle_deg = st->target_angle_deg;
            }
        }

        st->servo_active_ms += dt_ms;
        if (st->current_angle_deg == st->target_angle_deg &&
            st->servo_active_ms >= MG_SERVO_POWER_SETTLE_MS) {
            st->servo_power_on = false;
        }
    }

    /* 3. Dual-color LED state (Warm White mail slot + Green confirmation/online) */
    if (st->green_confirm_ms > 0u) {
        st->green_confirm_ms = (st->green_confirm_ms > dt_ms) ? (st->green_confirm_ms - dt_ms) : 0u;
        st->led_grn_duty = 220u;
        st->led_ww_duty = 0u;
    } else if (st->flag_raised) {
        st->led_ww_duty = compute_breathing_duty(st->phase_ms, 2400u);
        st->led_grn_duty = st->low_battery_warn ? ((st->phase_ms % 1000u < 150u) ? 160u : 0u) : 0u;
    } else if (st->low_battery_warn) {
        /* Gentle double-blink on warm-white diffuser to warn of outdoor battery */
        uint32_t m = st->phase_ms % 3000u;
        st->led_ww_duty = (m < 120u || (m >= 260u && m < 380u)) ? 140u : 0u;
        st->led_grn_duty = 0u;
    } else {
        /* Idle standby: very subtle green heartbeat */
        st->led_ww_duty = 0u;
        st->led_grn_duty = 16u;
    }

    return action;
}

uint16_t mg_dock_angle_to_pwm_us(int16_t angle_deg) {
    /* Maps -90 deg (lowered toward +Y) -> 1000us, 0 deg (raised) -> 2000us (safe sub-micro servo span) */
    if (angle_deg < MG_FLAG_ANGLE_LOWERED_DEG) angle_deg = MG_FLAG_ANGLE_LOWERED_DEG;
    if (angle_deg > MG_FLAG_ANGLE_RAISED_DEG) angle_deg = MG_FLAG_ANGLE_RAISED_DEG;
    int32_t span = (int32_t)(angle_deg - MG_FLAG_ANGLE_LOWERED_DEG); /* 0..90 */
    return (uint16_t)(1000 + (span * 1000) / 90);
}
