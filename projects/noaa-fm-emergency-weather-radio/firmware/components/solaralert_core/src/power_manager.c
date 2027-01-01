#include "power_manager.h"

#include <string.h>

void sa_power_init(sa_power_state_t *st, uint32_t screen_timeout_ms) {
    if (!st) return;
    memset(st, 0, sizeof(*st));
    st->mode = SA_PWR_ACTIVE;
    st->oled_enabled = true;
    st->speaker_amp_enabled = true;
    st->powerbank_5v_allowed = true;
    st->charging_allowed = true;
    st->screen_timeout_ms = (screen_timeout_ms == 0U) ? 15000U : screen_timeout_ms;
}

uint8_t sa_power_mv_to_soc(uint16_t vbat_mv) {
    /* Piecewise-linear 18650 Li-ion discharge curve */
    static const uint16_t mv_pts[] = {3000U, 3300U, 3550U, 3700U, 3850U, 4020U, 4180U};
    static const uint8_t pct_pts[] = {0U, 10U, 25U, 50U, 72U, 90U, 100U};
    const size_t n = sizeof(mv_pts) / sizeof(mv_pts[0]);

    if (vbat_mv <= mv_pts[0]) return 0U;
    if (vbat_mv >= mv_pts[n - 1U]) return 100U;
    for (size_t i = 0; i + 1U < n; ++i) {
        if (vbat_mv >= mv_pts[i] && vbat_mv <= mv_pts[i + 1U]) {
            uint32_t num = (uint32_t)(vbat_mv - mv_pts[i]) * (uint32_t)(pct_pts[i + 1U] - pct_pts[i]);
            uint32_t den = (uint32_t)(mv_pts[i + 1U] - mv_pts[i]);
            return (uint8_t)(pct_pts[i] + num / den);
        }
    }
    return 50U;
}

void sa_power_update(sa_power_state_t *st, const sa_power_inputs_t *in, uint32_t dt_ms) {
    if (!st || !in) return;

    st->soc_percent = sa_power_mv_to_soc(in->vbat_mv);
    st->charging_allowed = (in->temp_c >= SA_NTC_MIN_CHG_C) && (in->temp_c <= SA_NTC_MAX_CHG_C);

    /* Protect emergency radio reserve: cut off 5V reverse phone charging below 3.35V */
    st->powerbank_5v_allowed = (in->vbat_mv > SA_VBAT_RESERVE_CUTOFF_MV) && (in->temp_c <= 55);

    if (in->alert_wake_active) {
        st->idle_ms = 0U;
        st->mode = SA_PWR_ACTIVE;
        st->oled_enabled = true;
        st->speaker_amp_enabled = true;
        return;
    }

    if (in->vbat_mv <= SA_VBAT_CRITICAL_MV && !in->usb_in_present && !in->solar_mppt_active) {
        st->mode = SA_PWR_CRITICAL_RESERVE;
        st->oled_enabled = false;
        st->speaker_amp_enabled = false;
        return;
    }

    if (in->user_activity) {
        st->idle_ms = 0U;
        st->mode = SA_PWR_ACTIVE;
        st->oled_enabled = true;
        st->speaker_amp_enabled = in->audio_active;
        return;
    }

    st->idle_ms += dt_ms;
    if (st->idle_ms >= st->screen_timeout_ms) {
        st->oled_enabled = false;
        if (in->audio_active) {
            /* Ultra-low-power screen-off listening mode: keep radio & amp, shut OLED & sleep MCU */
            st->mode = SA_PWR_SCREEN_OFF_LISTEN;
            st->speaker_amp_enabled = true;
        } else if (in->noaa_watch_enabled) {
            /* Deep NOAA alert watch: OLED off, speaker muted until 1050Hz wake */
            st->mode = SA_PWR_NOAA_WATCH_SLEEP;
            st->speaker_amp_enabled = false;
        } else {
            st->mode = SA_PWR_SCREEN_OFF_LISTEN;
            st->speaker_amp_enabled = false;
        }
    } else {
        st->mode = SA_PWR_ACTIVE;
        st->oled_enabled = true;
        st->speaker_amp_enabled = in->audio_active;
    }
}
