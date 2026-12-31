#ifndef GUILD16_CLOCK_RENDER_H
#define GUILD16_CLOCK_RENDER_H

#include "clock_types.h"

#ifdef __cplusplus
extern "C" {
#endif

/**
 * Render the digital clock display according to `cfg` and `now`.
 */
void clock_render_digital(clock_frame_t *frame,
                          const clock_config_t *cfg,
                          const clock_time_t *now);

/**
 * Render full-screen system status overlay (AP mode, WiFi connecting, OTA progress).
 * `progress_pct` is 0..100 for OTA overlay; `tick_ms` animates spinners/pulses.
 */
void clock_render_overlay(clock_frame_t *frame,
                          clock_overlay_t overlay,
                          uint8_t progress_pct,
                          uint32_t tick_ms);

#ifdef __cplusplus
}
#endif

#endif /* GUILD16_CLOCK_RENDER_H */
