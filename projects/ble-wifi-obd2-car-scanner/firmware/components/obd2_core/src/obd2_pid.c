#include "obd2_pid.h"
#include <string.h>

bool obd2_decode_mode01_pid(const uint8_t *payload, size_t len, obd2_pid_reading_t *out) {
    if (!payload || !out || len < 3u || payload[0] != 0x41u) {
        if (out) {
            memset(out, 0, sizeof(*out));
        }
        return false;
    }

    memset(out, 0, sizeof(*out));
    uint8_t pid = payload[1];
    out->pid = pid;

    switch (pid) {
        case PID_ENGINE_LOAD:
            out->name = "Engine Load";
            out->unit = "%";
            out->value = ((double)payload[2] * 100.0) / 255.0;
            out->valid = true;
            return true;

        case PID_COOLANT_TEMP:
            out->name = "Coolant Temp";
            out->unit = "C";
            out->value = (double)payload[2] - 40.0;
            out->valid = true;
            return true;

        case PID_STFT_BANK1:
            out->name = "Short Term Fuel Trim B1";
            out->unit = "%";
            out->value = (((double)payload[2] - 128.0) * 100.0) / 128.0;
            out->valid = true;
            return true;

        case PID_INTAKE_MAP:
            out->name = "Intake MAP";
            out->unit = "kPa";
            out->value = (double)payload[2];
            out->valid = true;
            return true;

        case PID_ENGINE_RPM:
            if (len < 4u) {
                return false;
            }
            out->name = "Engine RPM";
            out->unit = "rpm";
            out->value = ((double)(((uint16_t)payload[2] << 8) | payload[3])) / 4.0;
            out->valid = true;
            return true;

        case PID_VEHICLE_SPEED:
            out->name = "Vehicle Speed";
            out->unit = "km/h";
            out->value = (double)payload[2];
            out->valid = true;
            return true;

        case PID_INTAKE_AIR_TEMP:
            out->name = "Intake Air Temp";
            out->unit = "C";
            out->value = (double)payload[2] - 40.0;
            out->valid = true;
            return true;

        case PID_THROTTLE_POS:
            out->name = "Throttle Position";
            out->unit = "%";
            out->value = ((double)payload[2] * 100.0) / 255.0;
            out->valid = true;
            return true;

        case PID_CONTROL_VOLTAGE:
            if (len < 4u) {
                return false;
            }
            out->name = "Control Module Voltage";
            out->unit = "V";
            out->value = ((double)(((uint16_t)payload[2] << 8) | payload[3])) / 1000.0;
            out->valid = true;
            return true;

        default:
            return false;
    }
}

uint32_t obd2_vbat_mv_from_adc_mv(uint32_t adc_mv) {
    /* Hardware divider R3=100k, R4=15k => Vbat = Vadc * (100 + 15) / 15 = Vadc * 23 / 3 */
    return (uint32_t)(((uint64_t)adc_mv * 23u + 1u) / 3u);
}
