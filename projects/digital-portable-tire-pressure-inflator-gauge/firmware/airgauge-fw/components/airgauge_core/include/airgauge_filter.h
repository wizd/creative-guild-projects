#ifndef AIRGAUGE_FILTER_H
#define AIRGAUGE_FILTER_H

#include <stdbool.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

#define AIRGAUGE_MEDIAN_WINDOW 7

/* XGZP6847A 0-1000 kPa ratiometric analog voltage range (at 5.0V supply) */
#define XGZP6847A_V_MIN_VALID  0.20
#define XGZP6847A_V_ZERO       0.50
#define XGZP6847A_V_FULL_SCALE 4.50
#define XGZP6847A_V_MAX_VALID  4.80

typedef struct {
    double zero_offset_kpa;  /* Subtracted from raw reading */
    double span_scale;       /* Multiplied after zero subtraction */
} airgauge_cal_t;

typedef struct {
    double ring[AIRGAUGE_MEDIAN_WINDOW];
    size_t count;
    size_t head;
    double ema_kpa;
    bool initialized;
    double alpha_idle;
    double alpha_pumping;
} airgauge_filter_t;

void airgauge_cal_init_default(airgauge_cal_t *cal);
bool airgauge_cal_set_zero(airgauge_cal_t *cal, double raw_atmospheric_kpa);
bool airgauge_cal_set_two_point(airgauge_cal_t *cal,
                                double raw_zero_kpa,
                                double raw_ref_kpa,
                                double true_ref_kpa);
double airgauge_cal_apply(const airgauge_cal_t *cal, double raw_kpa);

bool airgauge_xgzp6847a_volts_to_kpa(double sensor_volts, double *out_raw_kpa);

void airgauge_filter_init(airgauge_filter_t *flt, double alpha_idle, double alpha_pumping);
void airgauge_filter_reset(airgauge_filter_t *flt);
double airgauge_filter_update(airgauge_filter_t *flt, double sample_kpa, bool pump_running);

#ifdef __cplusplus
}
#endif

#endif /* AIRGAUGE_FILTER_H */
