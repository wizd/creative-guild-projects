#include "aquaguard_sht40.h"

uint8_t ag_sht40_crc8(const uint8_t *data, size_t len) {
    uint8_t crc = 0xFFU;
    for (size_t i = 0; i < len; ++i) {
        crc ^= data[i];
        for (int b = 0; b < 8; ++b) {
            if (crc & 0x80U) {
                crc = (uint8_t)((crc << 1) ^ 0x31U);
            } else {
                crc = (uint8_t)(crc << 1);
            }
        }
    }
    return crc;
}

bool ag_sht40_parse_frame(const uint8_t frame[6], ag_sht40_reading_t *out) {
    if (!frame || !out) {
        return false;
    }
    if (ag_sht40_crc8(&frame[0], 2) != frame[2]) {
        return false;
    }
    if (ag_sht40_crc8(&frame[3], 2) != frame[5]) {
        return false;
    }

    uint16_t raw_t = (uint16_t)(((uint16_t)frame[0] << 8) | frame[1]);
    uint16_t raw_rh = (uint16_t)(((uint16_t)frame[3] << 8) | frame[4]);

    /* Datasheet formulas:
     * T(C) = -45 + 175 * raw_t / 65535
     * RH(%) = -6 + 125 * raw_rh / 65535, clamped to [0, 100]
     */
    int64_t temp_mc = -45000LL + ((175000LL * (int64_t)raw_t + 32767LL) / 65535LL);
    int64_t rh_mrh = -6000LL + ((125000LL * (int64_t)raw_rh + 32767LL) / 65535LL);
    if (rh_mrh < 0) {
        rh_mrh = 0;
    }
    if (rh_mrh > 100000) {
        rh_mrh = 100000;
    }

    out->temp_mc = (int32_t)temp_mc;
    out->humidity_mrh = (int32_t)rh_mrh;
    return true;
}

bool ag_sht40_update_freeze_latch(int32_t temp_mc, bool prev_freeze, int32_t trigger_mc, int32_t clear_mc) {
    if (clear_mc < trigger_mc) {
        clear_mc = trigger_mc;
    }
    if (!prev_freeze) {
        return temp_mc < trigger_mc;
    }
    return temp_mc < clear_mc;
}
