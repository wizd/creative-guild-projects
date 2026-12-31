#ifndef PH_SENSOR_H
#define PH_SENSOR_H

#include "aquarium_hal.h"
#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    float neutral_ph;          /* Typically 6.86 (or 7.00) */
    float neutral_mv;          /* Measured mV at neutral buffer (~1650 mV on MCP6002 AFE) */
    float slope_mv_per_ph_25c; /* Negative for standard glass electrode (~ -59.16 mV/pH @ 25C) */
    float cal_temp_c;          /* Calibration temperature reference (25.0 C) */
} ph_calibration_t;

typedef struct {
    ph_calibration_t cal;
    float last_ph;
    float last_mv;
    bool valid;
    uint8_t consecutive_errors;
} ph_sensor_ctx_t;

/* Initialize pH sensor with default ideal Nernst calibration */
void ph_sensor_init(ph_sensor_ctx_t *ctx, const ph_calibration_t *cal);

/* Return default calibration for onboard MCP6002 1.65V-biased pH front-end */
ph_calibration_t ph_sensor_default_cal(void);

/* Convert millivolts to pH with Nernst temperature compensation */
float ph_sensor_mv_to_ph(const ph_calibration_t *cal, float mv, float temp_c);

/* Sample ADC 16x with trimmed median filter, validate range, and compute pH */
aqua_err_t ph_sensor_read(ph_sensor_ctx_t *ctx, float water_temp_c, float *out_ph);

/* Two-point calibration helpers */
aqua_err_t ph_sensor_calibrate_neutral(ph_sensor_ctx_t *ctx, float buffer_ph, float measured_mv);
aqua_err_t ph_sensor_calibrate_slope(ph_sensor_ctx_t *ctx, float buffer_ph, float measured_mv, float temp_c);

#ifdef __cplusplus
}
#endif

#endif /* PH_SENSOR_H */
