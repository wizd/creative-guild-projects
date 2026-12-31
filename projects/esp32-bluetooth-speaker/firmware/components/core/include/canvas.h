// SPDX-License-Identifier: MIT
// 128x64 one-bit canvas in SSD1306 page layout with a UTF-8 bitmap font.
#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define CANVAS_W 128
#define CANVAS_H 64
#define CANVAS_PAGES (CANVAS_H / 8)
#define FONT_H 16

typedef struct {
    uint8_t px[CANVAS_PAGES][CANVAS_W];
} canvas_t;

typedef struct {
    const uint8_t *data;
    size_t size;
    uint16_t ranges;
} font_t;

bool font_open(font_t *f, const uint8_t *data, size_t size);
uint32_t utf8_next(const char **s); // 0 at end of string, U+FFFD for bad bytes
int text_width(const font_t *f, const char *s);

void canvas_clear(canvas_t *c);
void canvas_rect(canvas_t *c, int x, int y, int w, int h, bool fill);
// row: text row 0..3. Glyphs are clipped to x0 <= x < x1.
void canvas_text(canvas_t *c, const font_t *f, int x, int row, int x0, int x1, const char *s);
// Horizontal offset for a line that is `width` wide in a `view` wide window.
int scroll_offset(int width, int view, uint32_t elapsed_ms);
