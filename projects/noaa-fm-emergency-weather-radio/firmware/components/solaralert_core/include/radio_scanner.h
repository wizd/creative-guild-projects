#ifndef SOLARALERT_RADIO_SCANNER_H
#define SOLARALERT_RADIO_SCANNER_H

#include "band_tuner.h"
#include "goertzel_1050hz.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    int8_t rssi_dbuv;
    int8_t snr_db;
    bool valid_carrier;
} sa_signal_metrics_t;

typedef bool (*sa_rf_probe_fn_t)(sa_band_t band, uint32_t freq_khz, sa_signal_metrics_t *out, void *ctx);

size_t sa_scanner_auto_scan(
    sa_band_t band,
    uint16_t step_khz,
    int8_t min_rssi_dbuv,
    int8_t min_snr_db,
    sa_rf_probe_fn_t probe_fn,
    void *probe_ctx,
    sa_station_t *out_stations,
    size_t max_stations);

typedef struct {
    uint8_t current_ch;
    uint8_t strongest_ch;
    int8_t strongest_rssi;
    bool locked_alert;
    uint8_t alert_ch;
    uint32_t poll_interval_ms;
    uint32_t elapsed_ms;
} sa_noaa_watcher_t;

void sa_noaa_watcher_init(sa_noaa_watcher_t *w, uint32_t poll_interval_ms);
/* Advance watcher by dt_ms; returns true if a channel was polled during this tick. */
bool sa_noaa_watcher_tick(
    sa_noaa_watcher_t *w,
    uint32_t dt_ms,
    sa_rf_probe_fn_t probe_fn,
    void *probe_ctx,
    bool tone_1050hz_detected);

#ifdef __cplusplus
}
#endif

#endif /* SOLARALERT_RADIO_SCANNER_H */
