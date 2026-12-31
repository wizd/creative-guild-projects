#ifndef GUILD16_PIXEL_FONT_H
#define GUILD16_PIXEL_FONT_H

#include "clock_types.h"

#ifdef __cplusplus
extern "C" {
#endif

/** Draw a 3x5 digit (0..9) or uppercase letter/symbol at top-left (x, y). */
void pixel_font_draw_3x5(clock_frame_t *frame, int x, int y, char ch, clock_rgb_t color);

/** Draw a bold 4x6 digit (0..9) at top-left (x, y). Ideal for stacked 2-row clock. */
void pixel_font_draw_digit_4x6(clock_frame_t *frame, int x, int y, uint8_t digit, clock_rgb_t color);

/** Draw a crisp 5x7 uppercase/digit glyph at top-left (x, y). */
void pixel_font_draw_5x7(clock_frame_t *frame, int x, int y, char ch, clock_rgb_t color);

/** Draw a centered short string using the 3x5 font (4px advance per char). */
void pixel_font_draw_str_3x5(clock_frame_t *frame, int x, int y, const char *str, clock_rgb_t color);

#ifdef __cplusplus
}
#endif

#endif /* GUILD16_PIXEL_FONT_H */
