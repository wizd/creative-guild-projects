#pragma once
#include <stdint.h>

#define GFX_W 128
#define GFX_H 64

/* 1 bpp framebuffer in SH1106/SSD1306 page order: byte = 8 vertical pixels, LSB on top. */
typedef struct { uint8_t px[GFX_W * GFX_H / 8]; } gfx_t;

typedef struct { uint16_t cp; uint8_t w; uint16_t off; } glyph_t;
typedef struct { uint8_t h, n; const glyph_t *g; const uint8_t *bits; } font_t; /* rows of (w+7)/8 bytes, MSB left */

extern const font_t font_small; /* 8 px ASCII */
extern const font_t font_label; /* 16 px, only the glyphs used by ui.c */
extern const font_t font_big;   /* 30 px digits */

void gfx_clear(gfx_t *g);
void gfx_pixel(gfx_t *g, int x, int y);
void gfx_hline(gfx_t *g, int x0, int x1, int y);
int gfx_text(gfx_t *g, const font_t *f, int x, int y, const char *utf8); /* returns the end x */
int gfx_width(const font_t *f, const char *utf8);
