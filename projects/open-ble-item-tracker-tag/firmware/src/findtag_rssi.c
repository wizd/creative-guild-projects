#include "findtag_rssi.h"
#include <math.h>
#include <string.h>

void findtag_rssi_init(findtag_rssi_filter_t *f, double tx_power_1m, double path_loss_n) {
    memset(f, 0, sizeof(*f));
    f->q_proc = 0.08;
    f->r_meas = 2.50;
    f->p_cov = 4.0;
    f->tx_power_1m = tx_power_1m;
    f->path_loss_n = path_loss_n > 1.0 ? path_loss_n : 2.2;
}

static double compute_median(const double *vals, uint8_t n) {
    double tmp[FINDTAG_RSSI_MEDIAN_WIN];
    for (uint8_t i = 0; i < n; ++i) {
        tmp[i] = vals[i];
    }
    for (uint8_t i = 1; i < n; ++i) {
        double key = tmp[i];
        int j = (int)i - 1;
        while (j >= 0 && tmp[j] > key) {
            tmp[j + 1] = tmp[j];
            j--;
        }
        tmp[j + 1] = key;
    }
    if ((n & 1U) == 1U) {
        return tmp[n / 2U];
    }
    return 0.5 * (tmp[n / 2U - 1U] + tmp[n / 2U]);
}

double findtag_rssi_update(findtag_rssi_filter_t *f, double raw_rssi_dbm) {
    /* Clamp physically plausible BLE RSSI range */
    if (raw_rssi_dbm > -15.0) raw_rssi_dbm = -15.0;
    if (raw_rssi_dbm < -110.0) raw_rssi_dbm = -110.0;

    f->median_buf[f->head] = raw_rssi_dbm;
    f->head = (uint8_t)((f->head + 1U) % FINDTAG_RSSI_MEDIAN_WIN);
    if (f->count < FINDTAG_RSSI_MEDIAN_WIN) {
        f->count++;
    }

    double z_med = compute_median(f->median_buf, f->count);

    if (!f->kalman_init) {
        f->x_est = z_med;
        f->p_cov = 2.0;
        f->kalman_init = true;
        return f->x_est;
    }

    /* 1D Kalman Predict + Update */
    double p_pred = f->p_cov + f->q_proc;
    double k_gain = p_pred / (p_pred + f->r_meas);
    f->x_est = f->x_est + k_gain * (z_med - f->x_est);
    f->p_cov = (1.0 - k_gain) * p_pred;
    return f->x_est;
}

double findtag_rssi_estimate_distance_m(const findtag_rssi_filter_t *f) {
    if (!f->kalman_init) {
        return 10.0;
    }
    double exponent = (f->tx_power_1m - f->x_est) / (10.0 * f->path_loss_n);
    double dist = pow(10.0, exponent);
    if (dist < 0.15) dist = 0.15;
    if (dist > 35.0) dist = 35.0;
    return dist;
}

findtag_proximity_zone_t findtag_rssi_zone(double distance_m) {
    if (distance_m < 1.0)  return FINDTAG_ZONE_IMMEDIATE;
    if (distance_m < 3.5)  return FINDTAG_ZONE_NEAR;
    if (distance_m < 10.0) return FINDTAG_ZONE_FAR;
    return FINDTAG_ZONE_WEAK;
}
