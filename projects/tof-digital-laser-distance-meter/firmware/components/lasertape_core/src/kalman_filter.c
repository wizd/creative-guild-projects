#include "kalman_filter.h"
#include "lasertape_types.h"

#include <math.h>
#include <stdlib.h>

#define LT_MAX_BURST_SAMPLES 64U

static int cmp_float(const void *a, const void *b) {
    float fa = *(const float *)a;
    float fb = *(const float *)b;
    return (fa > fb) - (fa < fb);
}

void lt_kalman_init(lt_kalman_t *kf, float process_noise_q, float meas_noise_r, float jump_thresh_mm) {
    if (!kf) {
        return;
    }
    kf->x = 0.0f;
    kf->p = 1.0f;
    kf->q = (process_noise_q > 0.0f) ? process_noise_q : 0.08f;
    kf->r = (meas_noise_r > 0.0f) ? meas_noise_r : 2.5f;
    kf->jump_thresh_mm = (jump_thresh_mm > 0.0f) ? jump_thresh_mm : 35.0f;
    kf->initialized = false;
}

void lt_kalman_reset(lt_kalman_t *kf) {
    if (!kf) {
        return;
    }
    kf->x = 0.0f;
    kf->p = 1.0f;
    kf->initialized = false;
}

float lt_kalman_update(lt_kalman_t *kf, float measurement_mm) {
    if (!kf) {
        return measurement_mm;
    }
    if (!kf->initialized) {
        kf->x = measurement_mm;
        kf->p = kf->r;
        kf->initialized = true;
        return kf->x;
    }

    /* Innovation gating: fast re-lock when user aims at a new target surface */
    float innovation = fabsf(measurement_mm - kf->x);
    if (innovation > kf->jump_thresh_mm) {
        kf->x = measurement_mm;
        kf->p = kf->r;
        return kf->x;
    }

    /* Predict */
    float p_pred = kf->p + kf->q;

    /* Update */
    float k_gain = p_pred / (p_pred + kf->r);
    kf->x = kf->x + k_gain * (measurement_mm - kf->x);
    kf->p = (1.0f - k_gain) * p_pred;
    return kf->x;
}

lt_multisample_result_t lt_multisample_iqr_kalman(
    lt_kalman_t *kf,
    const float *samples_mm,
    size_t count
) {
    lt_multisample_result_t res = {0.0f, 0.0f, 0.0f, 0U, false};
    if (!kf || !samples_mm || count == 0U) {
        return res;
    }

    float valid_buf[LT_MAX_BURST_SAMPLES];
    size_t n = 0U;
    size_t limit = (count > LT_MAX_BURST_SAMPLES) ? LT_MAX_BURST_SAMPLES : count;

    for (size_t i = 0U; i < limit; ++i) {
        float v = samples_mm[i];
        if (!isnan(v) && isfinite(v) && v >= LT_RANGE_MIN_MM && v <= LT_RANGE_MAX_MM) {
            valid_buf[n++] = v;
        }
    }

    if (n == 0U) {
        return res;
    }

    qsort(valid_buf, n, sizeof(float), cmp_float);

    float median = (n % 2U == 1U)
        ? valid_buf[n / 2U]
        : 0.5f * (valid_buf[n / 2U - 1U] + valid_buf[n / 2U]);
    res.raw_median_mm = median;

    /* IQR outlier rejection when >= 4 valid samples */
    float low_bound = LT_RANGE_MIN_MM;
    float high_bound = LT_RANGE_MAX_MM;
    if (n >= 4U) {
        float q1 = valid_buf[n / 4U];
        float q3 = valid_buf[(3U * n) / 4U];
        float iqr = q3 - q1;
        /* Keep minimum tolerance band of 2.0 mm so clean identical readings don't collapse */
        float margin = (iqr * 1.5f > 2.0f) ? (iqr * 1.5f) : 2.0f;
        low_bound = q1 - margin;
        high_bound = q3 + margin;
    }

    float sum = 0.0f;
    float inliers[LT_MAX_BURST_SAMPLES];
    size_t accepted = 0U;
    for (size_t i = 0U; i < n; ++i) {
        if (valid_buf[i] >= low_bound && valid_buf[i] <= high_bound) {
            inliers[accepted++] = valid_buf[i];
            sum += valid_buf[i];
        }
    }

    if (accepted == 0U) {
        inliers[0] = median;
        sum = median;
        accepted = 1U;
    }

    float mean = sum / (float)accepted;
    float var_sum = 0.0f;
    for (size_t i = 0U; i < accepted; ++i) {
        float d = inliers[i] - mean;
        var_sum += d * d;
    }
    res.stddev_mm = (accepted > 1U) ? sqrtf(var_sum / (float)(accepted - 1U)) : 0.0f;
    res.accepted_count = accepted;
    res.filtered_mm = lt_kalman_update(kf, mean);
    res.valid = true;
    return res;
}
