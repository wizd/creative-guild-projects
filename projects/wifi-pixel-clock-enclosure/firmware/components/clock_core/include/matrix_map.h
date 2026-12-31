#ifndef GUILD16_MATRIX_MAP_H
#define GUILD16_MATRIX_MAP_H

#include "clock_types.h"

#ifdef __cplusplus
extern "C" {
#endif

/**
 * Map logical front-view coordinates (x: 0..15 left->right, y: 0..15 top->bottom)
 * to physical WS2812B LED index (0..255) according to matrix wiring configuration.
 */
uint16_t matrix_xy_to_index(uint8_t x, uint8_t y, const matrix_layout_t *layout);

/**
 * Remap a logical 16x16 frame into a linear physical LED array (length 256).
 */
void matrix_remap_frame(const clock_frame_t *logical_frame,
                        clock_rgb_t *physical_out,
                        const matrix_layout_t *layout);

#ifdef __cplusplus
}
#endif

#endif /* GUILD16_MATRIX_MAP_H */
