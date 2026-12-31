#pragma once
#include <stdbool.h>
#include <stdint.h>

/* Channels kept in the 24 h history and shown on the OLED, in display order. */
typedef enum { CH_TEMP, CH_HUM, CH_PRES, CH_PM25, CH_LUX, CH_AQI, CH_COUNT } channel_t;

/* One reading of every sensor. Missing values are NAN. */
typedef struct {
    float v[CH_COUNT];
    float pm1, pm10;
} sample_t;

extern const char *const channel_key[CH_COUNT]; /* JSON / MQTT / InfluxDB field names */
