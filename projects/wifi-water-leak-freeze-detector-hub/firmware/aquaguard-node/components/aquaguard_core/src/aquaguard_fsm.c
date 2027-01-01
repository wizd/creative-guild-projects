#include "aquaguard_fsm.h"
#include "aquaguard_power.h"
#include "aquaguard_sht40.h"
#include <stddef.h>

void ag_fsm_init(ag_fsm_t *fsm, const ag_config_t *cfg) {
    if (!fsm) {
        return;
    }
    if (cfg) {
        fsm->config = *cfg;
    } else {
        fsm->config.freeze_trigger_mc = AQUAGUARD_DEFAULT_FREEZE_TRIG_MC;
        fsm->config.freeze_clear_mc = AQUAGUARD_DEFAULT_FREEZE_CLEAR_MC;
        fsm->config.heartbeat_sec = AQUAGUARD_DEFAULT_HEARTBEAT_SEC;
        fsm->config.mute_duration_sec = AQUAGUARD_DEFAULT_MUTE_SEC;
        fsm->config.battery_type = AG_BAT_2X_AAA_ALKALINE;
    }
    fsm->state = AG_STATE_SLEEP;
    fsm->freeze_latched = false;
    fsm->muted_until_sec = 0U;
    fsm->alarm_seq = 0U;
}

void ag_fsm_apply_server_sync(ag_fsm_t *fsm, uint32_t now_sec, bool remote_mute_active, int32_t freeze_threshold_mc) {
    if (!fsm) {
        return;
    }
    if (freeze_threshold_mc >= -20000 && freeze_threshold_mc <= 15000) {
        fsm->config.freeze_trigger_mc = freeze_threshold_mc;
        fsm->config.freeze_clear_mc = freeze_threshold_mc + 1500;
    }
    if (remote_mute_active) {
        fsm->muted_until_sec = now_sec + fsm->config.mute_duration_sec;
    }
}

const char *ag_leak_source_str(ag_leak_source_t src) {
    switch (src) {
        case AG_LEAK_FLOOR: return "floor";
        case AG_LEAK_DRIP:  return "drip";
        case AG_LEAK_BOTH:  return "both";
        default:            return "none";
    }
}

const char *ag_wake_reason_str(ag_wake_reason_t reason) {
    switch (reason) {
        case AG_WAKE_TIMER_HEARTBEAT: return "heartbeat_timer";
        case AG_WAKE_LEAK_IRQ:        return "leak_comparator_irq";
        case AG_WAKE_TOUCH_PAD:       return "capacitive_touch";
        default:                      return "cold_boot";
    }
}

ag_fsm_output_t ag_fsm_step(ag_fsm_t *fsm, const ag_sensor_sample_t *sample) {
    ag_fsm_output_t out;
    out.state = AG_STATE_SLEEP;
    out.leak_source = AG_LEAK_NONE;
    out.freeze_active = false;
    out.low_battery = false;
    out.buzzer_on = false;
    out.wifi_tx_required = false;
    out.remote_muted = false;
    out.muted_until_sec = 0U;
    out.next_sleep_sec = fsm ? fsm->config.heartbeat_sec : AQUAGUARD_DEFAULT_HEARTBEAT_SEC;
    out.battery_pct = 0U;
    out.event_type = "heartbeat";

    if (!fsm || !sample) {
        return out;
    }

    /* 1. Evaluate probes */
    if (sample->floor_probe_wet && sample->drip_probe_wet) {
        out.leak_source = AG_LEAK_BOTH;
    } else if (sample->floor_probe_wet) {
        out.leak_source = AG_LEAK_FLOOR;
    } else if (sample->drip_probe_wet) {
        out.leak_source = AG_LEAK_DRIP;
    }
    bool leak_detected = (out.leak_source != AG_LEAK_NONE);

    /* 2. Evaluate freeze hysteresis */
    if (sample->sht40_valid) {
        fsm->freeze_latched = ag_sht40_update_freeze_latch(
            sample->temp_mc,
            fsm->freeze_latched,
            fsm->config.freeze_trigger_mc,
            fsm->config.freeze_clear_mc
        );
    }
    out.freeze_active = fsm->freeze_latched;

    /* 3. Evaluate battery */
    out.battery_pct = ag_battery_mv_to_pct(sample->battery_mv, fsm->config.battery_type);
    out.low_battery = ag_battery_is_low(sample->battery_mv, fsm->config.battery_type);

    /* 4. Handle capacitive touch pad with wet-lockout guard */
    bool touch_valid_self_test = sample->touch_pressed && (sample->touch_hold_ms >= AQUAGUARD_SELF_TEST_HOLD_MS);
    bool touch_wet_locked = leak_detected && (sample->ms_since_leak_edge < AQUAGUARD_WET_LOCKOUT_MS);
    bool touch_valid_mute = sample->touch_pressed &&
                            !touch_wet_locked &&
                            (sample->touch_hold_ms >= AQUAGUARD_MUTE_MIN_HOLD_MS) &&
                            (sample->touch_hold_ms < AQUAGUARD_SELF_TEST_HOLD_MS);

    if (touch_valid_self_test && !leak_detected) {
        fsm->state = AG_STATE_SELF_TEST;
        out.state = AG_STATE_SELF_TEST;
        out.buzzer_on = true;
        out.wifi_tx_required = true;
        out.event_type = "self_test";
        out.next_sleep_sec = fsm->config.heartbeat_sec;
        fsm->alarm_seq++;
        return out;
    }

    if (touch_valid_mute && (leak_detected || out.freeze_active)) {
        fsm->muted_until_sec = sample->now_sec + fsm->config.mute_duration_sec;
    }

    bool mute_active = (fsm->muted_until_sec > sample->now_sec);
    out.muted_until_sec = mute_active ? fsm->muted_until_sec : 0U;
    out.remote_muted = mute_active;

    /* 5. Priority arbitration: LEAK > FREEZE > HEARTBEAT/BOOT */
    if (leak_detected) {
        fsm->state = mute_active ? AG_STATE_MUTED : AG_STATE_LEAK_ALARM;
        out.state = fsm->state;
        out.buzzer_on = !mute_active;
        out.wifi_tx_required = true;
        out.event_type = mute_active ? "leak_muted" : "leak_alarm";
        /* Re-check every 60s while wet (or when mute expires) */
        out.next_sleep_sec = 60U;
        fsm->alarm_seq++;
        return out;
    }

    /* Dry again -> clear any stale mute timer */
    if (!out.freeze_active) {
        fsm->muted_until_sec = 0U;
        out.muted_until_sec = 0U;
        out.remote_muted = false;
    }

    if (out.freeze_active) {
        fsm->state = mute_active ? AG_STATE_MUTED : AG_STATE_FREEZE_WARNING;
        out.state = fsm->state;
        out.buzzer_on = !mute_active;
        out.wifi_tx_required = true;
        out.event_type = "freeze_warning";
        /* Re-sample every 15 minutes during freeze alert */
        out.next_sleep_sec = 900U;
        fsm->alarm_seq++;
        return out;
    }

    /* Normal dry & safe temperature: heartbeat / cold boot / dry recovery */
    fsm->state = AG_STATE_HEARTBEAT;
    out.state = AG_STATE_HEARTBEAT;
    out.buzzer_on = false;
    out.wifi_tx_required = (sample->wake_reason == AG_WAKE_TIMER_HEARTBEAT ||
                            sample->wake_reason == AG_WAKE_COLD_BOOT ||
                            sample->wake_reason == AG_WAKE_LEAK_IRQ ||
                            out.low_battery);
    out.event_type = out.low_battery ? "low_battery_heartbeat" : "heartbeat";
    out.next_sleep_sec = fsm->config.heartbeat_sec;
    fsm->alarm_seq++;
    return out;
}
