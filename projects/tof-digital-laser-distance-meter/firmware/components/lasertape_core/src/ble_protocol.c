#include "ble_protocol.h"

#include <math.h>
#include <stdio.h>

uint8_t lt_crc8_smbus(const uint8_t *data, size_t len) {
    uint8_t crc = 0x00U;
    for (size_t i = 0U; i < len; ++i) {
        crc ^= data[i];
        for (int b = 0; b < 8; ++b) {
            if (crc & 0x80U) {
                crc = (uint8_t)((crc << 1) ^ 0x07U);
            } else {
                crc <<= 1;
            }
        }
    }
    return crc;
}

static uint16_t clamp_u16(float v) {
    if (v <= 0.0f) {
        return 0U;
    }
    if (v >= 65535.0f) {
        return 65535U;
    }
    return (uint16_t)lroundf(v);
}

static int16_t clamp_i16(float v) {
    if (v <= -32768.0f) {
        return -32768;
    }
    if (v >= 32767.0f) {
        return 32767;
    }
    return (int16_t)lroundf(v);
}

bool lt_ble_encode_frame(const lt_measurement_frame_t *frame, uint8_t out_buf[LT_BLE_FRAME_SIZE]) {
    if (!frame || !out_buf) {
        return false;
    }

    uint16_t dist_x10 = clamp_u16(frame->distance_mm * 10.0f);
    int16_t pitch_x10 = clamp_i16(frame->pitch_deg * 10.0f);
    int16_t roll_x10 = clamp_i16(frame->roll_deg * 10.0f);
    uint8_t batt = (frame->battery_pct > 100U) ? 100U : frame->battery_pct;

    out_buf[0] = LT_BLE_MAGIC_0;
    out_buf[1] = LT_BLE_MAGIC_1;
    out_buf[2] = (uint8_t)(frame->seq & 0xFFU);
    out_buf[3] = (uint8_t)((frame->seq >> 8) & 0xFFU);
    out_buf[4] = (uint8_t)frame->mode;
    out_buf[5] = (uint8_t)frame->datum;
    out_buf[6] = (uint8_t)(dist_x10 & 0xFFU);
    out_buf[7] = (uint8_t)((dist_x10 >> 8) & 0xFFU);
    out_buf[8] = (uint8_t)((uint16_t)pitch_x10 & 0xFFU);
    out_buf[9] = (uint8_t)(((uint16_t)pitch_x10 >> 8) & 0xFFU);
    out_buf[10] = (uint8_t)((uint16_t)roll_x10 & 0xFFU);
    out_buf[11] = (uint8_t)(((uint16_t)roll_x10 >> 8) & 0xFFU);
    out_buf[12] = batt;
    out_buf[13] = frame->flags;
    out_buf[14] = 0x01U; /* protocol version 1 */
    out_buf[15] = lt_crc8_smbus(out_buf, 15U);
    return true;
}

bool lt_ble_decode_frame(const uint8_t buf[LT_BLE_FRAME_SIZE], lt_measurement_frame_t *out_frame) {
    if (!buf || !out_frame) {
        return false;
    }
    if (buf[0] != LT_BLE_MAGIC_0 || buf[1] != LT_BLE_MAGIC_1) {
        return false;
    }
    if (lt_crc8_smbus(buf, 15U) != buf[15]) {
        return false;
    }

    uint16_t seq = (uint16_t)buf[2] | ((uint16_t)buf[3] << 8);
    uint16_t dist_x10 = (uint16_t)buf[6] | ((uint16_t)buf[7] << 8);
    int16_t pitch_x10 = (int16_t)((uint16_t)buf[8] | ((uint16_t)buf[9] << 8));
    int16_t roll_x10 = (int16_t)((uint16_t)buf[10] | ((uint16_t)buf[11] << 8));

    out_frame->seq = seq;
    out_frame->mode = (lt_mode_t)buf[4];
    out_frame->datum = (lt_datum_t)buf[5];
    out_frame->distance_mm = (float)dist_x10 / 10.0f;
    out_frame->pitch_deg = (float)pitch_x10 / 10.0f;
    out_frame->roll_deg = (float)roll_x10 / 10.0f;
    out_frame->battery_pct = buf[12];
    out_frame->flags = buf[13];
    return true;
}

size_t lt_serial_format_json(const lt_measurement_frame_t *frame, char *out_str, size_t max_len) {
    if (!frame || !out_str || max_len == 0U) {
        return 0U;
    }
    static const char *const datum_names[] = {"front", "rear", "tripod"};
    static const char *const mode_names[] = {
        "single", "continuous", "area", "volume", "pythagoras_single", "pythagoras_double", "level"
    };
    const char *d_str = ((unsigned)frame->datum < 3U) ? datum_names[frame->datum] : "rear";
    const char *m_str = ((unsigned)frame->mode < 7U) ? mode_names[frame->mode] : "single";

    int n = snprintf(
        out_str,
        max_len,
        "{\"v\":1,\"seq\":%u,\"mode\":\"%s\",\"datum\":\"%s\",\"distance_mm\":%.1f,"
        "\"pitch_deg\":%.1f,\"roll_deg\":%.1f,\"battery_pct\":%u,\"level_locked\":%s}\n",
        (unsigned)frame->seq,
        m_str,
        d_str,
        (double)frame->distance_mm,
        (double)frame->pitch_deg,
        (double)frame->roll_deg,
        (unsigned)frame->battery_pct,
        (frame->flags & LT_FLAG_LEVEL_LOCKED) ? "true" : "false"
    );
    if (n < 0 || (size_t)n >= max_len) {
        return 0U;
    }
    return (size_t)n;
}
