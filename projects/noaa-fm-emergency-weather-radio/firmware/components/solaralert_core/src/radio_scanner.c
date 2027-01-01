#include "radio_scanner.h"

#include <stdio.h>
#include <string.h>

static void sort_stations_by_rssi(sa_station_t *arr, size_t n) {
    for (size_t i = 1; i < n; ++i) {
        sa_station_t key = arr[i];
        size_t j = i;
        while (j > 0U) {
            bool swap = (key.rssi_dbuv > arr[j - 1].rssi_dbuv) ||
                        (key.rssi_dbuv == arr[j - 1].rssi_dbuv && key.snr_db > arr[j - 1].snr_db) ||
                        (key.rssi_dbuv == arr[j - 1].rssi_dbuv && key.snr_db == arr[j - 1].snr_db &&
                         key.freq_khz < arr[j - 1].freq_khz);
            if (!swap) break;
            arr[j] = arr[j - 1];
            --j;
        }
        arr[j] = key;
    }
}

size_t sa_scanner_auto_scan(
    sa_band_t band,
    uint16_t step_khz,
    int8_t min_rssi_dbuv,
    int8_t min_snr_db,
    sa_rf_probe_fn_t probe_fn,
    void *probe_ctx,
    sa_station_t *out_stations,
    size_t max_stations) {
    if (!probe_fn || !out_stations || max_stations == 0U) {
        return 0U;
    }

    size_t found = 0U;
    if (band == SA_BAND_NOAA_WB) {
        for (uint8_t i = 0; i < SA_NOAA_CHANNEL_COUNT; ++i) {
            sa_signal_metrics_t m = {0, 0, false};
            if (probe_fn(band, SA_NOAA_FREQS_KHZ[i], &m, probe_ctx) &&
                m.valid_carrier && m.rssi_dbuv >= min_rssi_dbuv && m.snr_db >= min_snr_db) {
                if (found < max_stations) {
                    sa_station_t st;
                    memset(&st, 0, sizeof(st));
                    st.band = band;
                    st.freq_khz = SA_NOAA_FREQS_KHZ[i];
                    st.rssi_dbuv = m.rssi_dbuv;
                    st.snr_db = m.snr_db;
                    snprintf(st.label, sizeof(st.label), "NOAA WX%u", (unsigned)(i + 1U));
                    out_stations[found++] = st;
                }
            }
        }
        sort_stations_by_rssi(out_stations, found);
        return found;
    }

    uint32_t min_f = (band == SA_BAND_FM) ? SA_FM_MIN_KHZ : SA_AM_MIN_KHZ;
    uint32_t max_f = (band == SA_BAND_FM) ? SA_FM_MAX_KHZ : SA_AM_MAX_KHZ;
    uint32_t step = (step_khz == 0U) ? ((band == SA_BAND_FM) ? 100U : 10U) : step_khz;

    for (uint32_t f = min_f; f <= max_f; f += step) {
        sa_signal_metrics_t m = {0, 0, false};
        if (!probe_fn(band, f, &m, probe_ctx)) continue;
        if (!m.valid_carrier || m.rssi_dbuv < min_rssi_dbuv || m.snr_db < min_snr_db) continue;

        /* Adjacent-channel dedup: keep stronger peak if immediately next to previous hit */
        if (found > 0U && (f - out_stations[found - 1U].freq_khz) == step) {
            if (m.rssi_dbuv > out_stations[found - 1U].rssi_dbuv) {
                out_stations[found - 1U].freq_khz = f;
                out_stations[found - 1U].rssi_dbuv = m.rssi_dbuv;
                out_stations[found - 1U].snr_db = m.snr_db;
                if (band == SA_BAND_FM) {
                    snprintf(out_stations[found - 1U].label, sizeof(out_stations[found - 1U].label),
                             "FM %.1f", (double)f / 1000.0);
                } else {
                    snprintf(out_stations[found - 1U].label, sizeof(out_stations[found - 1U].label),
                             "AM %u", (unsigned)f);
                }
            }
            continue;
        }

        if (found < max_stations) {
            sa_station_t st;
            memset(&st, 0, sizeof(st));
            st.band = band;
            st.freq_khz = f;
            st.rssi_dbuv = m.rssi_dbuv;
            st.snr_db = m.snr_db;
            if (band == SA_BAND_FM) {
                snprintf(st.label, sizeof(st.label), "FM %.1f", (double)f / 1000.0);
            } else {
                snprintf(st.label, sizeof(st.label), "AM %u", (unsigned)f);
            }
            out_stations[found++] = st;
        }
    }

    sort_stations_by_rssi(out_stations, found);
    return found;
}

void sa_noaa_watcher_init(sa_noaa_watcher_t *w, uint32_t poll_interval_ms) {
    if (!w) return;
    memset(w, 0, sizeof(*w));
    w->poll_interval_ms = (poll_interval_ms == 0U) ? 2000U : poll_interval_ms;
    w->strongest_rssi = -128;
}

bool sa_noaa_watcher_tick(
    sa_noaa_watcher_t *w,
    uint32_t dt_ms,
    sa_rf_probe_fn_t probe_fn,
    void *probe_ctx,
    bool tone_1050hz_detected) {
    if (!w || !probe_fn) return false;

    if (tone_1050hz_detected) {
        w->locked_alert = true;
        w->alert_ch = w->current_ch;
        return true;
    }

    if (w->locked_alert) {
        return false;
    }

    w->elapsed_ms += dt_ms;
    if (w->elapsed_ms < w->poll_interval_ms) {
        return false;
    }
    w->elapsed_ms = 0U;

    sa_signal_metrics_t m = {0, 0, false};
    if (probe_fn(SA_BAND_NOAA_WB, SA_NOAA_FREQS_KHZ[w->current_ch], &m, probe_ctx)) {
        if (m.valid_carrier && m.rssi_dbuv > w->strongest_rssi) {
            w->strongest_rssi = m.rssi_dbuv;
            w->strongest_ch = w->current_ch;
        }
    }

    w->current_ch = (uint8_t)((w->current_ch + 1U) % SA_NOAA_CHANNEL_COUNT);
    return true;
}
