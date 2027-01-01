#include "airgauge_filter.h"
#include "airgauge_units.h"
#include <math.h>
#include <string.h>

void airgauge_cal_init_default(airgauge_cal_t *cal) {
    if (!cal) return;
    cal->zero_offset_kpa = 0.0;
    cal->span_scale = 1.0;
}

bool airgauge_cal_set_zero(airgauge_cal_t *cal, double raw_atmospheric_kpa) {
    if (!cal) return false;
    if (fabs(raw_atmospheric_kpa) > 50.0) {
        return false; /* Reject implausible zero tare (>50 kPa / ~7.25 PSI drift) */
    }
    cal->zero_offset_kpa = raw_atmospheric_kpa;
    return true;
}

bool airgauge_cal_set_two_point(airgauge_cal_t *cal,
                                double raw_zero_kpa,
                                double raw_ref_kpa,
                                double true_ref_kpa) {
    if (!cal) return false;
    if (fabs(raw_zero_kpa) > 50.0 || true_ref_kpa < 30.0 || true_ref_kpa > AIRGAUGE_MAX_KPA) {
        return false;
    }
    double delta_raw = raw_ref_kpa - raw_zero_kpa;
    if (delta_raw < 10.0) {
        return false;
    }
    double scale = true_ref_kpa / delta_raw;
    if (scale < 0.80 || scale > 1.20) {
        return false; /* Reject >20% span error (likely faulty sensor or leak) */
    }
    cal->zero_offset_kpa = raw_zero_kpa;
    cal->span_scale = scale;
    return true;
}

double airgauge_cal_apply(const airgauge_cal_t *cal, double raw_kpa) {
    if (!cal) return raw_kpa;
    double v = (raw_kpa - cal->zero_offset_kpa) * cal->span_scale;
    return (v < 0.0) ? 0.0 : v;
}

bool airgauge_xgzp6847a_volts_to_kpa(double sensor_volts, double *out_raw_kpa) {
    if (!out_raw_kpa) return false;
    if (sensor_volts < XGZP6847A_V_MIN_VALID || sensor_volts > XGZP6847A_V_MAX_VALID) {
        return false; /* Open wire or shorted rail fault */
    }
    double kpa = ((sensor_volts - XGZP6847A_V_ZERO) / (XGZP6847A_V_FULL_SCALE - XGZP6847A_V_ZERO)) * AIRGAUGE_MAX_KPA;
    *out_raw_kpa = kpa;
    return true;
}

void airgauge_filter_init(airgauge_filter_t *flt, double alpha_idle, double alpha_pumping) {
    if (!flt) return;
    memset(flt, 0, sizeof(*flt));
    flt->alpha_idle = (alpha_idle > 0.0 && alpha_idle <= 1.0) ? alpha_idle : 0.30;
    flt->alpha_pumping = (alpha_pumping > 0.0 && alpha_pumping <= 1.0) ? alpha_pumping : 0.15;
}

void airgauge_filter_reset(airgauge_filter_t *flt) {
    if (!flt) return;
    double ai = flt->alpha_idle;
    double ap = flt->alpha_pumping;
    memset(flt, 0, sizeof(*flt));
    flt->alpha_idle = ai;
    flt->alpha_pumping = ap;
}

static double median_of(const double *arr, size_t n) {
    double tmp[AIRGAUGE_MEDIAN_WINDOW];
    for (size_t i = 0; i < n; ++i) {
        tmp[i] = arr[i];
    }
    /* Insertion sort on <= 5 elements */
    for (size_t i = 1; i < n; ++i) {
        double key = tmp[i];
        size_t j = i;
        while (j > 0 && tmp[j - 1] > key) {
            tmp[j] = tmp[j - 1];
            --j;
        }
        tmp[j] = key;
    }
    return tmp[n / 2];
}

double airgauge_filter_update(airgauge_filter_t *flt, double sample_kpa, bool pump_running) {
    if (!flt) return sample_kpa;
    flt->ring[flt->head] = sample_kpa;
    flt->head = (flt->head + 1) % AIRGAUGE_MEDIAN_WINDOW;
    if (flt->count < AIRGAUGE_MEDIAN_WINDOW) {
        flt->count++;
    }
    double med = median_of(flt->ring, flt->count);
    double alpha = pump_running ? flt->alpha_pumping : flt->alpha_idle;
    if (!flt->initialized) {
        flt->ema_kpa = med;
        flt->initialized = true;
    } else {
        flt->ema_kpa = alpha * med + (1.0 - alpha) * flt->ema_kpa;
    }
    return flt->ema_kpa;
}
