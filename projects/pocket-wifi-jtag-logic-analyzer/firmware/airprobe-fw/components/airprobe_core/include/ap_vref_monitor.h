#ifndef AIRPROBE_VREF_MONITOR_H
#define AIRPROBE_VREF_MONITOR_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    AP_VREF_DOMAIN_UNDERVOLT = 0,
    AP_VREF_DOMAIN_1V8,
    AP_VREF_DOMAIN_2V5,
    AP_VREF_DOMAIN_3V3,
    AP_VREF_DOMAIN_5V0,
    AP_VREF_DOMAIN_OVERVOLT
} ap_vref_domain_t;

typedef struct {
    uint16_t raw_adc_mv;        /* Calibrated ADC pin voltage (mV) */
    uint16_t target_vref_mv;    /* Reconstructed target VREF (mV) across 100k/100k divider */
    ap_vref_domain_t domain;
    bool safe_for_oe;           /* True only if 1650mV <= target_vref_mv <= 5500mV */
} ap_vref_status_t;

/**
 * Evaluate target VREF from calibrated ESP32-S3 ADC1_CH0 millivolts
 * using the onboard R6=100k / R7=100k voltage divider (2.0x scaling).
 */
ap_vref_status_t ap_vref_evaluate(uint16_t adc_pin_mv);

/**
 * Convert raw 12-bit ADC sample (0..4095) at 11dB attenuation (full-scale ~3100mV)
 * to approximate calibrated pin millivolts when eFuse calibration is unavailable.
 */
uint16_t ap_vref_raw12_to_pin_mv(uint16_t raw12, uint16_t vref_fullscale_mv);

const char *ap_vref_domain_str(ap_vref_domain_t domain);

#ifdef __cplusplus
}
#endif

#endif /* AIRPROBE_VREF_MONITOR_H */
