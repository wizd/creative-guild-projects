#include "aqi.h"
#include <math.h>
#include <stddef.h>

typedef struct { float c; int i; } bp_t;

/* HJ 633-2026, PM2.5 24 h (in force since 2026-03-01; the 2012 edition had 75 at IAQI 100). */
static const bp_t cn[] = {{0, 0}, {35, 50}, {60, 100}, {115, 150}, {150, 200}, {250, 300}, {350, 400}, {500, 500}};

/* US EPA segments (2024 revision) have gaps: 9.0 -> 9.1 moves 50 -> 51, so low and high ends differ. */
static const struct { float c_lo, c_hi; int i_lo, i_hi; } us[] = {
    {0.0f, 9.0f, 0, 50},       {9.1f, 35.4f, 51, 100},     {35.5f, 55.4f, 101, 150},
    {55.5f, 125.4f, 151, 200}, {125.5f, 225.4f, 201, 300}, {225.5f, 325.4f, 301, 500},
};

int aqi_from_pm25(float c, aqi_std_t std)
{
    if (isnan(c)) return -1;
    if (c < 0) c = 0;
    if (std == AQI_US) {
        c = floorf(c * 10.0f + 0.001f) / 10.0f; /* EPA truncates to 0.1 ug/m3 */
        for (size_t k = 0; k < sizeof us / sizeof *us; k++) {
            if (c <= us[k].c_hi + 0.01f) {
                float f = (c - us[k].c_lo) / (us[k].c_hi - us[k].c_lo);
                return (int)lroundf(us[k].i_lo + f * (us[k].i_hi - us[k].i_lo));
            }
        }
        return 500;
    }
    for (size_t k = 1; k < sizeof cn / sizeof *cn; k++) {
        if (c <= cn[k].c) {
            float f = (c - cn[k - 1].c) / (cn[k].c - cn[k - 1].c);
            return (int)ceilf(cn[k - 1].i + f * (cn[k].i - cn[k - 1].i) - 1e-4f); /* HJ 633 rounds up */
        }
    }
    return 500;
}

int aqi_level(int a)
{
    if (a < 0) return 0;
    if (a <= 50) return 1;
    if (a <= 100) return 2;
    if (a <= 150) return 3;
    if (a <= 200) return 4;
    if (a <= 300) return 5;
    return 6;
}
