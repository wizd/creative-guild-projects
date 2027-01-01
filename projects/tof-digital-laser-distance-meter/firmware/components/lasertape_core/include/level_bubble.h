#ifndef LASERTAPE_LEVEL_BUBBLE_H
#define LASERTAPE_LEVEL_BUBBLE_H

#include <stdbool.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    float alpha;          /* Complementary filter gyro weight, e.g. 0.96 */
    float pitch_deg;      /* Internal high-precision pitch */
    float roll_deg;       /* Internal high-precision roll */
    float pitch_zero_deg; /* User zero-calibration offset */
    float roll_zero_deg;  /* User zero-calibration offset */
    bool initialized;
} lt_level_t;

typedef struct {
    float pitch_deg;   /* Quantized to 0.1 deg */
    float roll_deg;    /* Quantized to 0.1 deg */
    bool level_locked; /* True when |pitch| <= 0.5 deg and |roll| <= 0.5 deg */
} lt_level_reading_t;

void lt_level_init(lt_level_t *lvl, float alpha);
void lt_level_set_zero(lt_level_t *lvl);
void lt_level_clear_zero(lt_level_t *lvl);

/**
 * Update dual-axis digital bubble level from 6-axis IMU sample.
 * ax, ay, az in g (or proportional raw units); gx, gy in deg/s; dt_sec in seconds.
 */
lt_level_reading_t lt_level_update(
    lt_level_t *lvl,
    float ax,
    float ay,
    float az,
    float gx_dps,
    float gy_dps,
    float dt_sec
);

#ifdef __cplusplus
}
#endif

#endif /* LASERTAPE_LEVEL_BUBBLE_H */
