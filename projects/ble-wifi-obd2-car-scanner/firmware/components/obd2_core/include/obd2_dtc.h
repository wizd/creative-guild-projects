#ifndef AUTOSCAN_OBD2_DTC_H
#define AUTOSCAN_OBD2_DTC_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define OBD2_MAX_DTCS 32u

typedef struct {
    char code[6]; /* e.g. "P0300\0" */
    uint16_t raw;
} obd2_dtc_t;

typedef enum {
    OBD2_CLEAR_ALLOWED = 0,
    OBD2_ERR_SAFETY_ENGINE_RUNNING,
    OBD2_ERR_SAFETY_VEHICLE_MOVING,
    OBD2_ERR_SAFETY_NOT_CONFIRMED
} obd2_clear_safety_t;

/**
 * Format a single 16-bit SAE J2012 DTC word into 5-char string (e.g. 0x0300 -> "P0300").
 */
bool obd2_format_dtc(uint16_t raw, char out_code[6]);

/**
 * Parse a Mode 03 OBD-II response payload (0x43 [count] [hi lo]... or 0x43 [hi lo]...).
 * Returns number of non-zero DTCs written into out_dtcs (up to max_dtcs).
 */
size_t obd2_parse_mode03_dtcs(const uint8_t *payload, size_t len, obd2_dtc_t *out_dtcs, size_t max_dtcs);

/**
 * Safety interlock for Mode 04 (Clear/Reset Emission-Related Diagnostic Information).
 * Per SAE J1979 / workshop safety practice, clearing DTCs MUST ONLY be performed
 * with Ignition ON, Engine OFF (KOEO: rpm == 0, speed == 0) and explicit user confirmation.
 */
obd2_clear_safety_t obd2_check_mode04_safety(double rpm, double speed_kmh, bool koeo_confirmed);

#ifdef __cplusplus
}
#endif

#endif /* AUTOSCAN_OBD2_DTC_H */
