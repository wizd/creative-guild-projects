#ifndef FINDTAG_RSSI_H
#define FINDTAG_RSSI_H

#include <stdbool.h>
#include <stdint.h>

#define FINDTAG_RSSI_MEDIAN_WIN 5U

typedef enum {
    FINDTAG_ZONE_IMMEDIATE = 0, /* < 1.0 m */
    FINDTAG_ZONE_NEAR      = 1, /* 1.0 - 3.5 m */
    FINDTAG_ZONE_FAR       = 2, /* 3.5 - 10.0 m */
    FINDTAG_ZONE_WEAK      = 3  /* >= 10.0 m */
} findtag_proximity_zone_t;

typedef struct {
    double   median_buf[FINDTAG_RSSI_MEDIAN_WIN];
    uint8_t  count;
    uint8_t  head;
    bool     kalman_init;
    double   x_est;   /* Filtered RSSI (dBm) */
    double   p_cov;   /* Estimate covariance */
    double   q_proc;  /* Process noise */
    double   r_meas;  /* Measurement noise */
    double   tx_power_1m;
    double   path_loss_n;
} findtag_rssi_filter_t;

void findtag_rssi_init(findtag_rssi_filter_t *f, double tx_power_1m, double path_loss_n);

/* Feed raw RSSI sample (dBm) and return smoothed RSSI (dBm) */
double findtag_rssi_update(findtag_rssi_filter_t *f, double raw_rssi_dbm);

/* Estimate distance (meters) from filtered RSSI using Log-Distance Path Loss model */
double findtag_rssi_estimate_distance_m(const findtag_rssi_filter_t *f);

/* Classify distance into proximity zone */
findtag_proximity_zone_t findtag_rssi_zone(double distance_m);

#endif /* FINDTAG_RSSI_H */
