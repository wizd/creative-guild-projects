#pragma once
#include <stdint.h>

typedef enum { AQI_CN = 0, AQI_US = 1 } aqi_std_t;

/* AQI sub-index for a PM2.5 mean in ug/m3. NAN in -> -1. Capped at 500.
 * CN: HJ 633-2026 24 h table. US: EPA 2024 24 h table. */
int aqi_from_pm25(float ugm3, aqi_std_t std);

/* Level 1..6 shared by both standards (0 = unknown). */
int aqi_level(int aqi);
