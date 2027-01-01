#ifndef LASERTAPE_KALMAN_FILTER_H
#define LASERTAPE_KALMAN_FILTER_H

#include <stdbool.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    float x;               /* Estimated distance (mm) */
    float p;               /* Estimation error covariance */
    float q;               /* Process noise covariance */
    float r;               /* Measurement noise covariance */
    float jump_thresh_mm;  /* Innovation threshold for target jump reset */
    bool initialized;
} lt_kalman_t;

typedef struct {
    float filtered_mm;
    float raw_median_mm;
    float stddev_mm;
    size_t accepted_count;
    bool valid;
} lt_multisample_result_t;

void lt_kalman_init(lt_kalman_t *kf, float process_noise_q, float meas_noise_r, float jump_thresh_mm);
void lt_kalman_reset(lt_kalman_t *kf);
float lt_kalman_update(lt_kalman_t *kf, float measurement_mm);

/**
 * Process a burst of raw ToF samples (e.g. 5..32 readings from VL53L4CX):
 * 1. Reject out-of-range samples (< 10 mm or > 6000 mm).
 * 2. Compute median & IQR and discard outliers beyond Q1 - 1.5*IQR .. Q3 + 1.5*IQR.
 * 3. Feed the trimmed mean into the 1D adaptive Kalman filter.
 */
lt_multisample_result_t lt_multisample_iqr_kalman(
    lt_kalman_t *kf,
    const float *samples_mm,
    size_t count
);

#ifdef __cplusplus
}
#endif

#endif /* LASERTAPE_KALMAN_FILTER_H */
