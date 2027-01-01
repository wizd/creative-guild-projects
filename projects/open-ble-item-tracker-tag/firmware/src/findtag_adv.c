#include "findtag_adv.h"
#include <string.h>

size_t findtag_adv_pack(
    const findtag_epoch_identity_t *id,
    uint8_t flags,
    uint8_t battery_pct,
    int8_t tx_power_dbm,
    uint8_t *out_buf,
    size_t out_cap
) {
    if (id == NULL || out_buf == NULL || out_cap < FINDTAG_ADV_PAYLOAD_LEN) {
        return 0U;
    }
    if (battery_pct > 100U) {
        battery_pct = 100U;
    }

    size_t pos = 0U;
    /* AD 1: Flags (3 bytes) */
    out_buf[pos++] = 0x02U;
    out_buf[pos++] = 0x01U;
    out_buf[pos++] = 0x06U; /* LE General Discoverable | BR/EDR Not Supported */

    /* AD 2: Complete 16-bit Service UUID 0xFD7A (4 bytes) */
    out_buf[pos++] = 0x03U;
    out_buf[pos++] = 0x03U;
    out_buf[pos++] = (uint8_t)(FINDTAG_SERVICE_UUID16 & 0xFFU);
    out_buf[pos++] = (uint8_t)((FINDTAG_SERVICE_UUID16 >> 8) & 0xFFU);

    /* AD 3: Service Data - 16-bit UUID (20 bytes total: len=19 + type=0x16 + uuid(2) + 16B payload) */
    out_buf[pos++] = 19U;
    out_buf[pos++] = 0x16U;
    out_buf[pos++] = (uint8_t)(FINDTAG_SERVICE_UUID16 & 0xFFU);
    out_buf[pos++] = (uint8_t)((FINDTAG_SERVICE_UUID16 >> 8) & 0xFFU);

    size_t auth_start = pos;
    out_buf[pos++] = FINDTAG_PROTO_VERSION;
    out_buf[pos++] = flags;
    out_buf[pos++] = battery_pct;
    out_buf[pos++] = (uint8_t)tx_power_dbm;
    out_buf[pos++] = (uint8_t)(id->epoch & 0xFFU);
    out_buf[pos++] = (uint8_t)((id->epoch >> 8) & 0xFFU);
    memcpy(out_buf + pos, id->tag_token, FINDTAG_TAG_TOKEN_LEN);
    pos += FINDTAG_TAG_TOKEN_LEN;

    /* 2-byte HMAC integrity tag over header + rotating token (14 bytes) */
    uint8_t auth2[2];
    findtag_compute_adv_auth(id->epoch_key, out_buf + auth_start, pos - auth_start, auth2);
    out_buf[pos++] = auth2[0];
    out_buf[pos++] = auth2[1];

    return pos; /* 27 bytes strictly <= 31 bytes */
}

bool findtag_adv_unpack(
    const uint8_t *buf,
    size_t len,
    findtag_adv_frame_t *out_frame,
    const uint8_t *optional_epoch_key
) {
    if (buf == NULL || out_frame == NULL || len < FINDTAG_ADV_PAYLOAD_LEN || len > FINDTAG_MAX_ADV_LEN) {
        return false;
    }
    if (buf[0] != 0x02U || buf[1] != 0x01U || buf[3] != 0x03U || buf[4] != 0x03U) {
        return false;
    }
    uint16_t uuid1 = (uint16_t)buf[5] | ((uint16_t)buf[6] << 8);
    if (uuid1 != FINDTAG_SERVICE_UUID16) {
        return false;
    }
    if (buf[7] != 19U || buf[8] != 0x16U) {
        return false;
    }
    uint16_t uuid2 = (uint16_t)buf[9] | ((uint16_t)buf[10] << 8);
    if (uuid2 != FINDTAG_SERVICE_UUID16) {
        return false;
    }

    out_frame->version = buf[11];
    if (out_frame->version != FINDTAG_PROTO_VERSION) {
        return false;
    }
    out_frame->flags = buf[12];
    out_frame->battery_pct = buf[13];
    if (out_frame->battery_pct > 100U) {
        return false;
    }
    out_frame->tx_power_dbm = (int8_t)buf[14];
    out_frame->epoch_lo16 = (uint16_t)buf[15] | ((uint16_t)buf[16] << 8);
    memcpy(out_frame->tag_token, buf + 17, FINDTAG_TAG_TOKEN_LEN);
    out_frame->auth_tag[0] = buf[25];
    out_frame->auth_tag[1] = buf[26];

    if (optional_epoch_key != NULL) {
        uint8_t expected[2];
        findtag_compute_adv_auth(optional_epoch_key, buf + 11, 14U, expected);
        if (!findtag_ct_memcmp(expected, out_frame->auth_tag, 2U)) {
            return false;
        }
    }
    return true;
}

uint16_t findtag_adv_interval_ms(findtag_adv_mode_t mode) {
    switch (mode) {
        case FINDTAG_ADV_FAST:     return 250U;
        case FINDTAG_ADV_LOST:     return 1000U;
        case FINDTAG_ADV_LOW_BATT: return 5000U;
        case FINDTAG_ADV_NORMAL:
        default:                   return 2000U;
    }
}

double findtag_estimate_battery_days(uint16_t interval_ms, double capacity_mah) {
    if (interval_ms == 0U || capacity_mah <= 0.0) {
        return 0.0;
    }
    /* nRF52840 with internal DC-DC enabled @ 3.0V:
     *   - System ON sleep + 32.768kHz RTC: 1.5 uA
     *   - 3-channel 0 dBm BLE legacy adv event (27B): ~16.5 uC per event
     *   - CR2032 usable derating factor (0.88 for pulsed ESR): applied conservatively
     */
    const double sleep_ua = 1.5;
    const double adv_charge_uc = 16.5;
    double adv_avg_ua = adv_charge_uc / ((double)interval_ms / 1000.0);
    double total_avg_ma = (sleep_ua + adv_avg_ua) / 1000.0;
    double usable_mah = capacity_mah * 0.88;
    return (usable_mah / total_avg_ma) / 24.0;
}
