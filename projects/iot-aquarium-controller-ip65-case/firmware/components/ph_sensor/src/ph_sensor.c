#include "ph_sensor.h"

#include <math.h>
#include <string.h>

#define PH_SAMPLE_COUNT       16U
#define PH_ADC_MIN_VALID_MV   100.0f  /* <100 mV indicates shorted/disconnected AFE */
#define PH_ADC_MAX_VALID_MV   3200.0f /* >3200 mV indicates saturated rail / open probe */
#define PH_MIN_VALID          0.5f
#define PH_MAX_VALID          13.5f
#define PH_SLOPE_MIN_ABS      35.0f   /* Below 60% Nernst efficiency = aged/broken probe */
#define PH_SLOPE_MAX_ABS      85.0f

ph_calibration_t ph_sensor_default_cal(void)
{
    ph_calibration_t cal;
    cal.neutral_ph = 6.86f;
    cal.neutral_mv = 1650.0f;
    cal.slope_mv_per_ph_25c = -59.16f;
    cal.cal_temp_c = 25.0f;
    return cal;
}

void ph_sensor_init(ph_sensor_ctx_t *ctx, const ph_calibration_t *cal)
{
    if (ctx == NULL) {
        return;
    }
    memset(ctx, 0, sizeof(*ctx));
    ctx->cal = (cal != NULL) ? *cal : ph_sensor_default_cal();
}

float ph_sensor_mv_to_ph(const ph_calibration_t *cal, float mv, float temp_c)
{
    if (cal == NULL || fabsf(cal->slope_mv_per_ph_25c) < 1.0f) {
        return 7.0f;
    }
    /* Clamp temperature used for Nernst compensation to sane liquid water range */
    if (temp_c < 0.0f || temp_c > 60.0f) {
        temp_c = 25.0f;
    }
    float temp_factor = (temp_c + 273.15f) / 298.15f;
    float eff_slope = cal->slope_mv_per_ph_25c * temp_factor;
    return cal->neutral_ph + (mv - cal->neutral_mv) / eff_slope;
}

static void sort_u32(uint32_t *arr, size_t n)
{
    for (size_t i = 1; i < n; ++i) {
        uint32_t key = arr[i];
        size_t j = i;
        while (j > 0 && arr[j - 1] > key) {
            arr[j] = arr[j - 1];
            --j;
        }
        arr[j] = key;
    }
}

aqua_err_t ph_sensor_read(ph_sensor_ctx_t *ctx, float water_temp_c, float *out_ph)
{
    if (ctx == NULL || out_ph == NULL) {
        return AQUA_ERR_INVALID_ARG;
    }

    uint32_t samples[PH_SAMPLE_COUNT];
    for (size_t i = 0; i < PH_SAMPLE_COUNT; ++i) {
        aqua_err_t err = aqua_hal_read_ph_mv(&samples[i]);
        if (err != AQUA_OK) {
            if (ctx->consecutive_errors < 255U) {
                ctx->consecutive_errors++;
            }
            if (ctx->consecutive_errors >= 3U) {
                ctx->valid = false;
            }
            return err;
        }
    }

    /* Trimmed mean: sort 16 samples, drop lowest 4 and highest 4, average middle 8 */
    sort_u32(samples, PH_SAMPLE_COUNT);
    uint64_t sum = 0;
    for (size_t i = 4; i < 12; ++i) {
        sum += samples[i];
    }
    float avg_mv = (float)sum / 8.0f;
    ctx->last_mv = avg_mv;

    if (avg_mv < PH_ADC_MIN_VALID_MV || avg_mv > PH_ADC_MAX_VALID_MV) {
        if (ctx->consecutive_errors < 255U) {
            ctx->consecutive_errors++;
        }
        if (ctx->consecutive_errors >= 3U) {
            ctx->valid = false;
        }
        return AQUA_ERR_HW;
    }

    float ph = ph_sensor_mv_to_ph(&ctx->cal, avg_mv, water_temp_c);
    if (ph < PH_MIN_VALID || ph > PH_MAX_VALID) {
        if (ctx->consecutive_errors < 255U) {
            ctx->consecutive_errors++;
        }
        if (ctx->consecutive_errors >= 3U) {
            ctx->valid = false;
        }
        return AQUA_ERR_HW;
    }

    ctx->last_ph = ph;
    ctx->valid = true;
    ctx->consecutive_errors = 0;
    *out_ph = ph;
    return AQUA_OK;
}

aqua_err_t ph_sensor_calibrate_neutral(ph_sensor_ctx_t *ctx, float buffer_ph, float measured_mv)
{
    if (ctx == NULL || buffer_ph < 6.0f || buffer_ph > 7.5f ||
        measured_mv < PH_ADC_MIN_VALID_MV || measured_mv > PH_ADC_MAX_VALID_MV) {
        return AQUA_ERR_INVALID_ARG;
    }
    ctx->cal.neutral_ph = buffer_ph;
    ctx->cal.neutral_mv = measured_mv;
    return AQUA_OK;
}

aqua_err_t ph_sensor_calibrate_slope(ph_sensor_ctx_t *ctx, float buffer_ph, float measured_mv, float temp_c)
{
    if (ctx == NULL || fabsf(buffer_ph - ctx->cal.neutral_ph) < 1.5f ||
        measured_mv < PH_ADC_MIN_VALID_MV || measured_mv > PH_ADC_MAX_VALID_MV) {
        return AQUA_ERR_INVALID_ARG;
    }
    if (temp_c < 0.0f || temp_c > 60.0f) {
        temp_c = 25.0f;
    }
    float temp_factor = (temp_c + 273.15f) / 298.15f;
    float measured_slope = (measured_mv - ctx->cal.neutral_mv) / (buffer_ph - ctx->cal.neutral_ph);
    float slope_25c = measured_slope / temp_factor;

    if (fabsf(slope_25c) < PH_SLOPE_MIN_ABS || fabsf(slope_25c) > PH_SLOPE_MAX_ABS) {
        return AQUA_ERR_HW;
    }
    ctx->cal.slope_mv_per_ph_25c = slope_25c;
    ctx->cal.cal_temp_c = temp_c;
    return AQUA_OK;
}
