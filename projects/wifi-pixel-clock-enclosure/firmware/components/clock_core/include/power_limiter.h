#ifndef GUILD16_POWER_LIMITER_H
#define GUILD16_POWER_LIMITER_H

#include "clock_types.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Conservative WS2812B-5050 electrical model:
 * - Quiescent controller IC draw: ~1 mA per LED (256 mA panel baseline)
 * - Full-scale channel current: ~20 mA per R/G/B channel (60 mA full white)
 */
#define WS2812_IDLE_MA_PER_LED     1u
#define WS2812_CH_MAX_MA           20u

typedef struct {
    uint32_t raw_estimated_ma;     /* Estimated draw before current-cap scaling */
    uint32_t limited_estimated_ma; /* Estimated draw after current-cap scaling */
    uint16_t scale_q8;             /* 0..256 fixed-point scale applied (256 = 1.0x) */
    bool capped;                   /* true if software limiter throttled this frame */
} power_budget_result_t;

/**
 * Apply perceptual gamma (~2.2) + global brightness scaling + software current cap
 * to a 256-pixel RGB888 frame.
 *
 * `in_frame` and `out_frame` may alias.
 */
power_budget_result_t power_limiter_apply(const clock_frame_t *in_frame,
                                          clock_frame_t *out_frame,
                                          uint8_t brightness,
                                          uint16_t max_current_ma,
                                          bool apply_gamma);

/**
 * Estimate WS2812B current draw (mA) for already-scaled RGB888 output pixels.
 */
uint32_t power_limiter_estimate_ma(const clock_rgb_t *pixels, size_t count);

/**
 * Lookup perceptual gamma-corrected 8-bit intensity (gamma ~= 2.2).
 */
uint8_t power_limiter_gamma8(uint8_t value);

#ifdef __cplusplus
}
#endif

#endif /* GUILD16_POWER_LIMITER_H */
