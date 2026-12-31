// SPDX-License-Identifier: MIT
#include "canvas.h"

#include <string.h>

/* Font blob, little endian:
 *   "BFN1", u16 range count, u16 reserved
 *   range: u16 first, u16 last, u16 width, u16 reserved, u32 offset
 *   glyph: width columns of the upper page, then width columns of the lower page
 */
#define HEADER 8
#define RANGE 12
#define FALLBACK 0x25A1 // white square

#define SCROLL_PAUSE_MS 1500
#define SCROLL_MS_PER_PX 40

static uint16_t rd16(const uint8_t *p)
{
    return p[0] | p[1] << 8;
}

static uint32_t rd32(const uint8_t *p)
{
    return rd16(p) | (uint32_t)rd16(p + 2) << 16;
}

bool font_open(font_t *f, const uint8_t *data, size_t size)
{
    *f = (font_t){0};
    if (size < HEADER || memcmp(data, "BFN1", 4) != 0) {
        return false;
    }
    uint16_t n = rd16(data + 4);
    if (size < HEADER + (size_t)n * RANGE) {
        return false;
    }
    for (int i = 0; i < n; i++) {
        const uint8_t *r = data + HEADER + i * RANGE;
        size_t glyphs = (size_t)rd16(r + 2) - rd16(r) + 1;
        if (rd16(r + 2) < rd16(r) || rd32(r + 8) + glyphs * rd16(r + 4) * 2 > size) {
            return false;
        }
    }
    f->data = data;
    f->size = size;
    f->ranges = n;
    return true;
}

static const uint8_t *glyph(const font_t *f, uint32_t cp, int *width)
{
    for (int i = 0; i < f->ranges; i++) {
        const uint8_t *r = f->data + HEADER + i * RANGE;
        if (cp >= rd16(r) && cp <= rd16(r + 2)) {
            *width = rd16(r + 4);
            return f->data + rd32(r + 8) + (cp - rd16(r)) * *width * 2;
        }
    }
    if (cp != FALLBACK) {
        return glyph(f, FALLBACK, width);
    }
    *width = 0;
    return NULL;
}

uint32_t utf8_next(const char **s)
{
    const uint8_t *p = (const uint8_t *)*s;
    if (*p == 0) {
        return 0;
    }
    uint32_t cp;
    int extra;
    if (*p < 0x80) {
        cp = *p;
        extra = 0;
    } else if ((*p & 0xE0) == 0xC0) {
        cp = *p & 0x1F;
        extra = 1;
    } else if ((*p & 0xF0) == 0xE0) {
        cp = *p & 0x0F;
        extra = 2;
    } else if ((*p & 0xF8) == 0xF0) {
        cp = *p & 0x07;
        extra = 3;
    } else {
        *s += 1;
        return 0xFFFD;
    }
    for (int i = 1; i <= extra; i++) {
        if ((p[i] & 0xC0) != 0x80) { // truncated sequence, also stops at NUL
            *s += i;
            return 0xFFFD;
        }
        cp = cp << 6 | (p[i] & 0x3F);
    }
    *s += extra + 1;
    return cp;
}

int text_width(const font_t *f, const char *s)
{
    int total = 0;
    uint32_t cp;
    while ((cp = utf8_next(&s)) != 0) {
        int w;
        glyph(f, cp, &w);
        total += w;
    }
    return total;
}

void canvas_clear(canvas_t *c)
{
    memset(c, 0, sizeof(*c));
}

static void pixel(canvas_t *c, int x, int y)
{
    if (x >= 0 && x < CANVAS_W && y >= 0 && y < CANVAS_H) {
        c->px[y / 8][x] |= 1 << (y % 8);
    }
}

void canvas_rect(canvas_t *c, int x, int y, int w, int h, bool fill)
{
    for (int j = 0; j < h; j++) {
        for (int i = 0; i < w; i++) {
            if (fill || i == 0 || j == 0 || i == w - 1 || j == h - 1) {
                pixel(c, x + i, y + j);
            }
        }
    }
}

void canvas_text(canvas_t *c, const font_t *f, int x, int row, int x0, int x1, const char *s)
{
    if (row < 0 || row * 2 + 1 >= CANVAS_PAGES) {
        return;
    }
    if (x0 < 0) {
        x0 = 0;
    }
    if (x1 > CANVAS_W) {
        x1 = CANVAS_W;
    }
    uint32_t cp;
    while (x < x1 && (cp = utf8_next(&s)) != 0) {
        int w;
        const uint8_t *g = glyph(f, cp, &w);
        for (int i = 0; g && i < w; i++) {
            if (x + i >= x0 && x + i < x1) {
                c->px[row * 2][x + i] |= g[i];
                c->px[row * 2 + 1][x + i] |= g[w + i];
            }
        }
        x += w;
    }
}

int scroll_offset(int width, int view, uint32_t elapsed_ms)
{
    if (width <= view) {
        return 0;
    }
    uint32_t travel = (uint32_t)(width - view) * SCROLL_MS_PER_PX;
    uint32_t t = elapsed_ms % (travel + 2 * SCROLL_PAUSE_MS);
    if (t < SCROLL_PAUSE_MS) {
        return 0;
    }
    t -= SCROLL_PAUSE_MS;
    return t >= travel ? width - view : (int)(t / SCROLL_MS_PER_PX);
}
