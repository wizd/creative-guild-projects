#ifndef RING_LED_H
#define RING_LED_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define RING_LED_COUNT 8U

typedef enum {
    RING_PATTERN_OFF = 0,
    RING_PATTERN_IDLE_BREATHE,  /* Soft slow breathing halo around Ø23mm ring */
    RING_PATTERN_DOORBELL_RING, /* Bright energetic pulse when visitor rings */
    RING_PATTERN_PIR_MOTION,    /* Dual-sided sweep when PIR detects motion */
    RING_PATTERN_INTERCOM,      /* Steady medium-bright ring while talking */
    RING_PATTERN_WIFI_PROV,     /* Rotating single-comet chase during SoftAP provisioning */
    RING_PATTERN_ERROR,         /* Double-flash alert on hardware/WiFi fault */
} ring_pattern_t;

/**
 * Compute 8-bit constant-current brightness (0..255) for each of the 8 ring LEDs
 * driven by AW9523B P0_0..P0_7 at animation time `tick_ms`.
 * `max_brightness` scales peak current (e.g. 128 = 50% of AW9523B IMAX).
 */
void ring_led_render(ring_pattern_t pattern,
                     uint32_t tick_ms,
                     uint8_t max_brightness,
                     uint8_t out_levels[RING_LED_COUNT]);

const char *ring_pattern_str(ring_pattern_t pattern);

#ifdef __cplusplus
}
#endif

#endif /* RING_LED_H */
