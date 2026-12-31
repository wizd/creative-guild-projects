#ifndef GUILD16_PIXEL_ANIM_H
#define GUILD16_PIXEL_ANIM_H

#include "clock_types.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    uint8_t fire_heat[CLOCK_LED_COUNT];
    uint8_t rain_pos[CLOCK_MATRIX_W];
    uint8_t rain_speed[CLOCK_MATRIX_W];
    uint8_t rain_len[CLOCK_MATRIX_W];
    uint32_t rng_state;
    uint32_t last_step_ms;
    bool initialized;
} pixel_anim_state_t;

void pixel_anim_init(pixel_anim_state_t *state, uint32_t seed);

void pixel_anim_render(clock_frame_t *frame,
                       pixel_anim_state_t *state,
                       const clock_config_t *cfg,
                       uint32_t now_ms);

/** Fast integer HSV (h:0..255, s:0..255, v:0..255) to RGB888. */
clock_rgb_t pixel_hsv_to_rgb(uint8_t h, uint8_t s, uint8_t v);

#ifdef __cplusplus
}
#endif

#endif /* GUILD16_PIXEL_ANIM_H */
