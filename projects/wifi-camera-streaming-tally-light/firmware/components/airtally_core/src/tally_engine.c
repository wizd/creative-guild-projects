#include "tally_engine.h"

#include <ctype.h>
#include <stdio.h>
#include <string.h>

void tally_config_default(tally_config_t *cfg, uint8_t camera_slot) {
    if (!cfg) return;
    memset(cfg, 0, sizeof(*cfg));
    uint8_t slot = (camera_slot >= 1 && camera_slot <= 8) ? camera_slot : 1;
    cfg->camera_slot = slot;
    snprintf(cfg->scene_pattern, sizeof(cfg->scene_pattern), "CAM%u", (unsigned)slot);
    cfg->front_brightness_pct = 75u;
    cfg->rear_ratio_pct = 25u;
    cfg->standby_rear_dot = true;
}

void tally_battery_from_adc_mv(uint16_t adc_pin_mv, bool charging, tally_battery_t *out_bat) {
    if (!out_bat) return;
    /* 100k / 100k 1% resistor divider -> Vbat = 2 * V_adc */
    uint32_t vbat = (uint32_t)adc_pin_mv * 2u;
    if (vbat > 4500u) vbat = 4500u;
    out_bat->voltage_mv = (uint16_t)vbat;
    out_bat->charging = charging;

    if (vbat <= AIRTALLY_CRIT_BATT_MV) {
        out_bat->soc_pct = 0u;
    } else if (vbat >= AIRTALLY_FULL_BATT_MV) {
        out_bat->soc_pct = 100u;
    } else {
        out_bat->soc_pct = (uint8_t)(((vbat - AIRTALLY_CRIT_BATT_MV) * 100u)
                                     / (AIRTALLY_FULL_BATT_MV - AIRTALLY_CRIT_BATT_MV));
    }
    out_bat->low_battery = (!charging && vbat < AIRTALLY_LOW_BATT_MV);
}

static bool str_contains_ci(const char *haystack, const char *needle) {
    if (!haystack || !needle || !needle[0]) return false;
    size_t nlen = strlen(needle);
    size_t hlen = strlen(haystack);
    if (nlen > hlen) return false;
    for (size_t i = 0; i + nlen <= hlen; ++i) {
        size_t j = 0;
        while (j < nlen && tolower((unsigned char)haystack[i + j]) == tolower((unsigned char)needle[j])) {
            ++j;
        }
        if (j == nlen) return true;
    }
    return false;
}

tally_state_t tally_resolve_from_obs(const tally_config_t *cfg, const obs_studio_state_t *obs) {
    if (!cfg || !obs) return TALLY_STATE_IDLE;
    char slot_tag[12];
    snprintf(slot_tag, sizeof(slot_tag), "CAM%u", (unsigned)cfg->camera_slot);

    const char *pat = cfg->scene_pattern[0] ? cfg->scene_pattern : slot_tag;

    if (str_contains_ci(obs->program_scene, pat) || str_contains_ci(obs->program_scene, slot_tag)) {
        return TALLY_STATE_PROGRAM;
    }
    if (obs->preview_scene[0] &&
        (str_contains_ci(obs->preview_scene, pat) || str_contains_ci(obs->preview_scene, slot_tag))) {
        return TALLY_STATE_PREVIEW;
    }
    if (obs->recording) {
        return TALLY_STATE_RECORDING;
    }
    if (obs->mic_muted) {
        return TALLY_STATE_MUTE_ALERT;
    }
    return TALLY_STATE_IDLE;
}

tally_state_t tally_resolve_from_vmix(const tally_config_t *cfg, const vmix_state_t *vmix) {
    if (!cfg || !vmix || cfg->camera_slot < 1 || cfg->camera_slot > VMIX_MAX_CAMERAS) {
        return TALLY_STATE_IDLE;
    }
    vmix_tally_code_t code = vmix->cam[cfg->camera_slot - 1];
    if (code == VMIX_TALLY_PROGRAM) return TALLY_STATE_PROGRAM;
    if (code == VMIX_TALLY_PREVIEW) return TALLY_STATE_PREVIEW;
    if (vmix->recording) return TALLY_STATE_RECORDING;
    return TALLY_STATE_IDLE;
}

static uint8_t scale_u8(uint8_t val, uint8_t pct, uint8_t cap) {
    uint32_t scaled = ((uint32_t)val * (uint32_t)pct) / 100u;
    if (scaled > cap) scaled = cap;
    return (uint8_t)scaled;
}

void tally_render_leds(
    tally_state_t state,
    const tally_config_t *cfg,
    const tally_battery_t *bat,
    uint32_t tick_ms,
    tally_rgb_t leds[AIRTALLY_TOTAL_LEDS]
) {
    if (!cfg || !leds) return;
    tally_rgb_t base = {0, 0, 0};
    switch (state) {
        case TALLY_STATE_PROGRAM:    base = (tally_rgb_t){255, 24, 24};  break; /* Broadcast Red */
        case TALLY_STATE_PREVIEW:    base = (tally_rgb_t){16, 224, 96};  break; /* Preview Green */
        case TALLY_STATE_RECORDING:  base = (tally_rgb_t){30, 120, 255}; break; /* Recording Blue */
        case TALLY_STATE_MUTE_ALERT: base = (tally_rgb_t){255, 152, 0};  break; /* Mute Warning Amber */
        case TALLY_STATE_IDLE:
        default:                     base = (tally_rgb_t){0, 0, 0};      break;
    }

    uint8_t front_pct = cfg->front_brightness_pct > 100 ? 100 : cfg->front_brightness_pct;
    uint8_t rear_pct = (uint8_t)(((uint32_t)front_pct * cfg->rear_ratio_pct) / 100u);
    if (rear_pct > 30u) rear_pct = 30u;

    tally_rgb_t front_col = {
        scale_u8(base.r, front_pct, 255u),
        scale_u8(base.g, front_pct, 255u),
        scale_u8(base.b, front_pct, 255u)
    };
    tally_rgb_t rear_col = {
        scale_u8(base.r, rear_pct, AIRTALLY_REAR_MAX_CHANNEL),
        scale_u8(base.g, rear_pct, AIRTALLY_REAR_MAX_CHANNEL),
        scale_u8(base.b, rear_pct, AIRTALLY_REAR_MAX_CHANNEL)
    };

    if (state == TALLY_STATE_IDLE && cfg->standby_rear_dot) {
        rear_col = (tally_rgb_t){6, 8, 12};
    }

    /* Low-battery alert (<3.45V): 0.5Hz amber-red blink on rear operator LED D8 without blinding talent */
    bool low_bat_blink_on = (bat && bat->low_battery && ((tick_ms / 500u) % 2u == 0u));

    for (int i = 0; i < AIRTALLY_FRONT_LEDS; ++i) {
        leds[i] = front_col;
    }
    leds[6] = rear_col;
    leds[7] = low_bat_blink_on ? (tally_rgb_t){48, 18, 0} : rear_col;

    /* When idle and low battery, also pulse outer front corner dim amber for immediate visibility */
    if (state == TALLY_STATE_IDLE && low_bat_blink_on) {
        leds[0] = (tally_rgb_t){36, 14, 0};
    }
}

uint8_t tally_cycle_brightness(uint8_t current_pct) {
    if (current_pct < 50u) return 50u;
    if (current_pct < 75u) return 75u;
    if (current_pct < 100u) return 100u;
    return 25u;
}

tally_btn_event_t tally_classify_button(uint32_t press_duration_ms, uint8_t tap_count) {
    if (press_duration_ms >= 3000u) return BTN_EVENT_WIFI_PROVISION;
    if (press_duration_ms >= 40u) {
        if (tap_count >= 2u) return BTN_EVENT_SELF_TEST;
        return BTN_EVENT_BRIGHTNESS_STEP;
    }
    return BTN_EVENT_NONE;
}
