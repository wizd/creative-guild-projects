#include "ring_led.h"

#include <math.h>
#include <stdbool.h>
#include <string.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

static inline uint8_t scale_u8(double norm01, uint8_t max_b)
{
    if (norm01 <= 0.0) {
        return 0;
    }
    if (norm01 >= 1.0) {
        return max_b;
    }
    return (uint8_t)(norm01 * (double)max_b + 0.5);
}

const char *ring_pattern_str(ring_pattern_t pattern)
{
    switch (pattern) {
    case RING_PATTERN_OFF:           return "off";
    case RING_PATTERN_IDLE_BREATHE:  return "idle";
    case RING_PATTERN_DOORBELL_RING: return "ring";
    case RING_PATTERN_PIR_MOTION:    return "motion";
    case RING_PATTERN_INTERCOM:      return "intercom";
    case RING_PATTERN_WIFI_PROV:     return "provisioning";
    case RING_PATTERN_ERROR:         return "error";
    default:                         return "off";
    }
}

void ring_led_render(ring_pattern_t pattern,
                     uint32_t tick_ms,
                     uint8_t max_brightness,
                     uint8_t out_levels[RING_LED_COUNT])
{
    if (!out_levels) {
        return;
    }
    memset(out_levels, 0, RING_LED_COUNT);

    switch (pattern) {
    case RING_PATTERN_OFF:
        break;

    case RING_PATTERN_IDLE_BREATHE: {
        /* 4-second calm breathing halo between 8% and 42% */
        double phase = (double)(tick_ms % 4000U) / 4000.0;
        double wave  = 0.5 - 0.5 * cos(2.0 * M_PI * phase);
        uint8_t lvl  = scale_u8(0.08 + 0.34 * wave, max_brightness);
        for (uint32_t i = 0; i < RING_LED_COUNT; ++i) {
            out_levels[i] = lvl;
        }
        break;
    }

    case RING_PATTERN_DOORBELL_RING: {
        /* Fast 600ms full-brightness pulse */
        double phase = (double)(tick_ms % 600U) / 600.0;
        double wave  = 0.5 - 0.5 * cos(2.0 * M_PI * phase);
        uint8_t lvl  = scale_u8(0.25 + 0.75 * wave, max_brightness);
        for (uint32_t i = 0; i < RING_LED_COUNT; ++i) {
            out_levels[i] = lvl;
        }
        break;
    }

    case RING_PATTERN_PIR_MOTION: {
        /* Dual opposite rotating spots (4 LEDs apart) */
        uint32_t head = (tick_ms / 110U) % RING_LED_COUNT;
        uint32_t opp  = (head + (RING_LED_COUNT / 2U)) % RING_LED_COUNT;
        for (uint32_t i = 0; i < RING_LED_COUNT; ++i) {
            if (i == head || i == opp) {
                out_levels[i] = max_brightness;
            } else if (((i + 1U) % RING_LED_COUNT) == head || ((i + 1U) % RING_LED_COUNT) == opp) {
                out_levels[i] = scale_u8(0.35, max_brightness);
            } else {
                out_levels[i] = scale_u8(0.06, max_brightness);
            }
        }
        break;
    }

    case RING_PATTERN_INTERCOM: {
        uint8_t lvl = scale_u8(0.75, max_brightness);
        for (uint32_t i = 0; i < RING_LED_COUNT; ++i) {
            out_levels[i] = lvl;
        }
        break;
    }

    case RING_PATTERN_WIFI_PROV: {
        /* Single comet chasing around Ø23mm ring */
        uint32_t head  = (tick_ms / 95U) % RING_LED_COUNT;
        uint32_t tail1 = (head + RING_LED_COUNT - 1U) % RING_LED_COUNT;
        uint32_t tail2 = (head + RING_LED_COUNT - 2U) % RING_LED_COUNT;
        out_levels[head]  = max_brightness;
        out_levels[tail1] = scale_u8(0.45, max_brightness);
        out_levels[tail2] = scale_u8(0.15, max_brightness);
        break;
    }

    case RING_PATTERN_ERROR: {
        /* Double-flash every 1200ms */
        uint32_t t = tick_ms % 1200U;
        bool on = (t < 150U) || (t >= 260U && t < 410U);
        uint8_t lvl = on ? max_brightness : 0U;
        for (uint32_t i = 0; i < RING_LED_COUNT; ++i) {
            out_levels[i] = lvl;
        }
        break;
    }
    }
}
