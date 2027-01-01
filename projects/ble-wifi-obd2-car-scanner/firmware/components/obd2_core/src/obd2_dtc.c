#include "obd2_dtc.h"
#include <string.h>

static char hex_digit(uint8_t nibble) {
    nibble &= 0x0Fu;
    return (nibble < 10u) ? (char)('0' + nibble) : (char)('A' + (nibble - 10u));
}

bool obd2_format_dtc(uint16_t raw, char out_code[6]) {
    if (!out_code || raw == 0u) {
        return false;
    }
    static const char prefixes[4] = {'P', 'C', 'B', 'U'};
    uint8_t sys = (uint8_t)((raw >> 14) & 0x03u);
    uint8_t d1  = (uint8_t)((raw >> 12) & 0x03u);
    uint8_t d2  = (uint8_t)((raw >> 8)  & 0x0Fu);
    uint8_t d3  = (uint8_t)((raw >> 4)  & 0x0Fu);
    uint8_t d4  = (uint8_t)(raw & 0x0Fu);

    out_code[0] = prefixes[sys];
    out_code[1] = (char)('0' + d1);
    out_code[2] = hex_digit(d2);
    out_code[3] = hex_digit(d3);
    out_code[4] = hex_digit(d4);
    out_code[5] = '\0';
    return true;
}

size_t obd2_parse_mode03_dtcs(const uint8_t *payload, size_t len, obd2_dtc_t *out_dtcs, size_t max_dtcs) {
    if (!payload || !out_dtcs || max_dtcs == 0u || len < 2u || payload[0] != 0x43u) {
        return 0u;
    }

    /*
     * ISO 15765-4 CAN Mode 03 response format:
     *   [0x43] [DTC_count] [hi1] [lo1] [hi2] [lo2] ...
     * Note: Some legacy ECUs omit DTC_count when payload length is odd (1 + 2*N).
     * When payload length is even (2 + 2*N) and byte[1] matches N (or byte[1]==0),
     * start decoding at offset 2; otherwise start at offset 1.
     */
    size_t offset = 1u;
    if ((len % 2u) == 0u) {
        uint8_t declared = payload[1];
        if (declared == 0u || (size_t)(2u + declared * 2u) <= len) {
            offset = 2u;
        }
    }

    size_t count = 0u;
    for (size_t i = offset; i + 1u < len && count < max_dtcs; i += 2u) {
        uint16_t raw = (uint16_t)(((uint16_t)payload[i] << 8) | payload[i + 1u]);
        if (raw == 0x0000u) {
            continue; /* Skip zero padding */
        }
        obd2_dtc_t item;
        memset(&item, 0, sizeof(item));
        item.raw = raw;
        if (obd2_format_dtc(raw, item.code)) {
            out_dtcs[count++] = item;
        }
    }
    return count;
}

obd2_clear_safety_t obd2_check_mode04_safety(double rpm, double speed_kmh, bool koeo_confirmed) {
    if (speed_kmh > 0.5) {
        return OBD2_ERR_SAFETY_VEHICLE_MOVING;
    }
    if (rpm > 50.0) {
        return OBD2_ERR_SAFETY_ENGINE_RUNNING;
    }
    if (!koeo_confirmed) {
        return OBD2_ERR_SAFETY_NOT_CONFIRMED;
    }
    return OBD2_CLEAR_ALLOWED;
}
