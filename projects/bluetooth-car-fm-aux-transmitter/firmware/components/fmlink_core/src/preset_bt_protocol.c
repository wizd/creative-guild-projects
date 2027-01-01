#include "fmlink_core.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

uint16_t fmlink_crc16_ccitt(const uint8_t *data, size_t len) {
    uint16_t crc = 0xFFFFU;
    for (size_t i = 0; i < len; i++) {
        crc ^= (uint16_t)data[i] << 8;
        for (int b = 0; b < 8; b++) {
            if ((crc & 0x8000U) != 0U) {
                crc = (uint16_t)((crc << 1) ^ 0x1021U);
            } else {
                crc <<= 1;
            }
        }
    }
    return crc;
}

void fmlink_presets_init_defaults(fmlink_preset_store_t *store) {
    if (store == NULL) {
        return;
    }
    memset(store, 0, sizeof(*store));
    store->presets_khz[0] = 88100U;
    store->presets_khz[1] = 97900U;
    store->presets_khz[2] = 107700U;
    store->active_slot = 0U;
    store->current_freq_khz = store->presets_khz[0];
    store->bass_boost = 1U; /* +3dB subtle car cabin warmth */
    store->stereo = true;
    store->preemphasis_us = 50U;
    store->output_mode = OUTPUT_AUTO_AUX;
    store->volume_pct = 75U;
    fmlink_presets_seal(store);
}

void fmlink_presets_seal(fmlink_preset_store_t *store) {
    if (store == NULL) {
        return;
    }
    store->crc16 = fmlink_crc16_ccitt((const uint8_t *)store, offsetof(fmlink_preset_store_t, crc16));
}

bool fmlink_presets_validate(const fmlink_preset_store_t *store) {
    if (store == NULL || store->active_slot >= FMLINK_PRESET_COUNT) {
        return false;
    }
    if (!fmlink_freq_is_valid(store->current_freq_khz)) {
        return false;
    }
    for (uint8_t i = 0; i < FMLINK_PRESET_COUNT; i++) {
        if (!fmlink_freq_is_valid(store->presets_khz[i])) {
            return false;
        }
    }
    uint16_t calc = fmlink_crc16_ccitt((const uint8_t *)store, offsetof(fmlink_preset_store_t, crc16));
    return calc == store->crc16;
}

bool fmlink_presets_set_slot(fmlink_preset_store_t *store, uint8_t slot, uint32_t freq_khz) {
    if (store == NULL || slot >= FMLINK_PRESET_COUNT || !fmlink_freq_is_valid(freq_khz)) {
        return false;
    }
    store->presets_khz[slot] = freq_khz;
    if (store->active_slot == slot) {
        store->current_freq_khz = freq_khz;
    }
    fmlink_presets_seal(store);
    return true;
}

uint32_t fmlink_presets_cycle_next(fmlink_preset_store_t *store) {
    if (store == NULL) {
        return FMLINK_FREQ_MIN_KHZ;
    }
    store->active_slot = (uint8_t)((store->active_slot + 1U) % FMLINK_PRESET_COUNT);
    store->current_freq_khz = store->presets_khz[store->active_slot];
    fmlink_presets_seal(store);
    return store->current_freq_khz;
}

/* ---- Bluetooth Auto-Reconnect FSM ---- */
void fmlink_bt_init(fmlink_bt_fsm_t *fsm, const uint8_t last_mac[6], bool has_mac) {
    if (fsm == NULL) {
        return;
    }
    memset(fsm, 0, sizeof(*fsm));
    fsm->max_retries = 5U;
    fsm->has_last_mac = has_mac && (last_mac != NULL);
    if (fsm->has_last_mac) {
        memcpy(fsm->last_mac, last_mac, 6U);
        fsm->state = BT_FSM_RECONNECTING;
        fsm->next_retry_at_ms = 0U;
    } else {
        fsm->state = BT_FSM_PAIRING_WAIT;
    }
}

void fmlink_bt_on_connect(fmlink_bt_fsm_t *fsm, const uint8_t mac[6]) {
    if (fsm == NULL) {
        return;
    }
    if (mac != NULL) {
        memcpy(fsm->last_mac, mac, 6U);
        fsm->has_last_mac = true;
    }
    fsm->state = BT_FSM_CONNECTED;
    fsm->retry_count = 0U;
    fsm->reconnect_trigger_pending = false;
}

void fmlink_bt_on_disconnect(fmlink_bt_fsm_t *fsm, uint32_t now_ms) {
    if (fsm == NULL) {
        return;
    }
    if (fsm->has_last_mac) {
        fsm->state = BT_FSM_RECONNECTING;
        fsm->retry_count = 0U;
        fsm->next_retry_at_ms = now_ms + 2000U;
    } else {
        fsm->state = BT_FSM_PAIRING_WAIT;
    }
}

bool fmlink_bt_tick(fmlink_bt_fsm_t *fsm, uint32_t now_ms) {
    if (fsm == NULL || fsm->state != BT_FSM_RECONNECTING) {
        return false;
    }
    if (now_ms < fsm->next_retry_at_ms) {
        return false;
    }
    if (fsm->retry_count >= fsm->max_retries) {
        fsm->state = BT_FSM_PAIRING_WAIT;
        fsm->reconnect_trigger_pending = false;
        return false;
    }
    fsm->retry_count++;
    /* Exponential backoff: 2s, 4s, 8s, 16s, 32s */
    uint32_t delay_ms = 2000U << (fsm->retry_count - 1U);
    fsm->next_retry_at_ms = now_ms + delay_ms;
    fsm->reconnect_trigger_pending = true;
    return true;
}

fmlink_ui_action_t fmlink_rotary_map_gesture(fmlink_rotary_event_t ev, bool in_tune_mode) {
    switch (ev) {
        case ROTARY_CW:           return in_tune_mode ? UI_ACTION_FREQ_UP : UI_ACTION_VOL_UP;
        case ROTARY_CCW:          return in_tune_mode ? UI_ACTION_FREQ_DOWN : UI_ACTION_VOL_DOWN;
        case ROTARY_CLICK_SINGLE: return UI_ACTION_AVRCP_PLAY_PAUSE;
        case ROTARY_CLICK_DOUBLE: return UI_ACTION_AVRCP_NEXT;
        case ROTARY_CLICK_TRIPLE: return UI_ACTION_AVRCP_PREV;
        case ROTARY_LONG_PRESS:   return UI_ACTION_CYCLE_PRESET;
        default:                  return UI_ACTION_NONE;
    }
}

/* ---- Device Init & Lightweight WebSerial JSON-Line Protocol ---- */
void fmlink_device_init(fmlink_device_state_t *dev) {
    if (dev == NULL) {
        return;
    }
    memset(dev, 0, sizeof(*dev));
    fmlink_presets_init_defaults(&dev->store);
    dev->rds.enabled = true;
    dev->rds.mirror_avrcp = true;
    dev->rds.pi_code = 0x54A8U;
    dev->rds.pty = 10U; /* Pop Music */
    fmlink_rds_sanitize_ps("FM-LINK ", dev->rds.ps);
    fmlink_rds_sanitize_rt("FM-Link Car Open-Source Bluetooth A2DP", dev->rds.rt);
    fmlink_batt_init(&dev->batt);
    fmlink_batt_update(&dev->batt, 14200U);
    fmlink_bt_init(&dev->bt, NULL, false);
    strncpy(dev->avrcp_track, "Ready for Bluetooth A2DP", sizeof(dev->avrcp_track) - 1U);
}

static bool extract_uint_field(const char *json, const char *key, uint32_t *out) {
    const char *p = strstr(json, key);
    if (p == NULL) {
        return false;
    }
    p = strchr(p, ':');
    if (p == NULL) {
        return false;
    }
    p++;
    while (*p == ' ' || *p == '\t') {
        p++;
    }
    if (*p < '0' || *p > '9') {
        return false;
    }
    *out = (uint32_t)strtoul(p, NULL, 10);
    return true;
}

static bool extract_str_field(const char *json, const char *key, char *out, size_t max_len) {
    const char *p = strstr(json, key);
    if (p == NULL) {
        return false;
    }
    p = strchr(p, ':');
    if (p == NULL) {
        return false;
    }
    p = strchr(p, '"');
    if (p == NULL) {
        return false;
    }
    p++;
    size_t i = 0;
    while (*p != '\0' && *p != '"' && i + 1U < max_len) {
        out[i++] = *p++;
    }
    out[i] = '\0';
    return true;
}

bool fmlink_serial_handle_line(fmlink_device_state_t *dev,
                               const char *line,
                               char *resp_buf,
                               size_t resp_size) {
    if (dev == NULL || line == NULL || resp_buf == NULL || resp_size < 64U) {
        return false;
    }
    if (strstr(line, "\"SET_FREQ\"") != NULL) {
        uint32_t f = 0;
        if (!extract_uint_field(line, "\"freq_khz\"", &f) || !fmlink_freq_is_valid(f)) {
            snprintf(resp_buf, resp_size, "{\"ok\":false,\"err\":\"INVALID_FREQ\"}\n");
            return false;
        }
        dev->store.current_freq_khz = f;
        fmlink_presets_seal(&dev->store);
    } else if (strstr(line, "\"SET_PRESET\"") != NULL) {
        uint32_t slot = 0, f = 0;
        if (!extract_uint_field(line, "\"slot\"", &slot) ||
            !extract_uint_field(line, "\"freq_khz\"", &f) ||
            !fmlink_presets_set_slot(&dev->store, (uint8_t)slot, f)) {
            snprintf(resp_buf, resp_size, "{\"ok\":false,\"err\":\"INVALID_PRESET\"}\n");
            return false;
        }
    } else if (strstr(line, "\"SET_EQ\"") != NULL) {
        uint32_t bass = dev->store.bass_boost;
        uint32_t pre = dev->store.preemphasis_us;
        (void)extract_uint_field(line, "\"bass_boost\"", &bass);
        (void)extract_uint_field(line, "\"preemphasis_us\"", &pre);
        if (bass > 3U) {
            bass = 3U;
        }
        dev->store.bass_boost = (uint8_t)bass;
        dev->store.preemphasis_us = (pre == 75U) ? 75U : 50U;
        if (strstr(line, "\"stereo\":false") != NULL) {
            dev->store.stereo = false;
        } else if (strstr(line, "\"stereo\":true") != NULL) {
            dev->store.stereo = true;
        }
        fmlink_presets_seal(&dev->store);
    } else if (strstr(line, "\"SET_RDS\"") != NULL) {
        char ps_tmp[16] = {0};
        char rt_tmp[80] = {0};
        if (extract_str_field(line, "\"ps\"", ps_tmp, sizeof(ps_tmp))) {
            fmlink_rds_sanitize_ps(ps_tmp, dev->rds.ps);
        }
        if (extract_str_field(line, "\"rt\"", rt_tmp, sizeof(rt_tmp))) {
            fmlink_rds_sanitize_rt(rt_tmp, dev->rds.rt);
        }
        if (strstr(line, "\"enabled\":false") != NULL) {
            dev->rds.enabled = false;
        } else if (strstr(line, "\"enabled\":true") != NULL) {
            dev->rds.enabled = true;
        }
    } else if (strstr(line, "\"GET_STATUS\"") == NULL) {
        snprintf(resp_buf, resp_size, "{\"ok\":false,\"err\":\"UNKNOWN_CMD\"}\n");
        return false;
    }

    qn8027_regs_t qn;
    qn8027_calc_regs(dev->store.current_freq_khz, QN8027_PAC_MAX_SAFE, dev->store.stereo, dev->store.preemphasis_us, &qn);

    snprintf(
        resp_buf,
        resp_size,
        "{\"ok\":true,\"freq_khz\":%u,\"presets\":[%u,%u,%u],\"active_slot\":%u,"
        "\"qn8027\":{\"ch\":%u,\"r00\":%u,\"r01\":%u,\"r04\":%u},"
        "\"bass_boost\":%u,\"stereo\":%s,\"vbat_mv\":%u,\"batt_state\":\"%s\",\"alarm\":%s}\n",
        (unsigned)dev->store.current_freq_khz,
        (unsigned)dev->store.presets_khz[0],
        (unsigned)dev->store.presets_khz[1],
        (unsigned)dev->store.presets_khz[2],
        (unsigned)dev->store.active_slot,
        (unsigned)qn.ch,
        (unsigned)qn.reg_system_00,
        (unsigned)qn.reg_ch1_01,
        (unsigned)qn.reg_pac_04,
        (unsigned)dev->store.bass_boost,
        dev->store.stereo ? "true" : "false",
        (unsigned)dev->batt.filtered_mv,
        fmlink_batt_state_name(dev->batt.state),
        dev->batt.alarm_active ? "true" : "false");
    return true;
}
