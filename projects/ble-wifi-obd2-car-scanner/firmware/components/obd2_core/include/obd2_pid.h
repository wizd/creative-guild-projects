#ifndef AUTOSCAN_OBD2_PID_H
#define AUTOSCAN_OBD2_PID_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    PID_SUPPORTED_01_20 = 0x00,
    PID_ENGINE_LOAD     = 0x04,
    PID_COOLANT_TEMP    = 0x05,
    PID_STFT_BANK1      = 0x06,
    PID_INTAKE_MAP      = 0x0B,
    PID_ENGINE_RPM      = 0x0C,
    PID_VEHICLE_SPEED   = 0x0D,
    PID_INTAKE_AIR_TEMP = 0x0F,
    PID_THROTTLE_POS    = 0x11,
    PID_CONTROL_VOLTAGE = 0x42
} obd2_pid_t;

typedef struct {
    uint8_t pid;
    const char *name;
    const char *unit;
    double value;
    bool valid;
} obd2_pid_reading_t;

/**
 * Decode an OBD-II Mode 01 response payload (starting with service byte 0x41, followed by PID & data bytes).
 */
bool obd2_decode_mode01_pid(const uint8_t *payload, size_t len, obd2_pid_reading_t *out);

/**
 * Convert raw ESP32-C3 ADC millivolts (from 100k/15k divider on GPIO0) into battery voltage in millivolts.
 * Ratio = (100k + 15k) / 15k = 115 / 15 = 7.666667x.
 */
uint32_t obd2_vbat_mv_from_adc_mv(uint32_t adc_mv);

#ifdef __cplusplus
}
#endif

#endif /* AUTOSCAN_OBD2_PID_H */
