#ifndef SOLARALERT_TYPES_H
#define SOLARALERT_TYPES_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    SA_BAND_FM = 0,
    SA_BAND_AM = 1,
    SA_BAND_NOAA_WB = 2,
} sa_band_t;

typedef struct {
    sa_band_t band;
    uint32_t freq_khz;
    int8_t rssi_dbuv;
    int8_t snr_db;
    char label[24];
} sa_station_t;

typedef enum {
    SA_PWR_ACTIVE = 0,
    SA_PWR_SCREEN_OFF_LISTEN = 1,
    SA_PWR_NOAA_WATCH_SLEEP = 2,
    SA_PWR_CRITICAL_RESERVE = 3,
} sa_power_mode_t;

typedef enum {
    SA_SPOTLIGHT_OFF = 0,
    SA_SPOTLIGHT_LOW = 1,
    SA_SPOTLIGHT_HIGH = 2,
    SA_SPOTLIGHT_STROBE = 3,
} sa_spotlight_mode_t;

#ifdef __cplusplus
}
#endif

#endif /* SOLARALERT_TYPES_H */
