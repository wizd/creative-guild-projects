#include "gfx.h"
#include <stddef.h>
#include <string.h>

void gfx_clear(gfx_t *g) { memset(g->px, 0, sizeof g->px); }

void gfx_pixel(gfx_t *g, int x, int y)
{
    if (x >= 0 && x < GFX_W && y >= 0 && y < GFX_H) g->px[y / 8 * GFX_W + x] |= (uint8_t)(1 << (y & 7));
}

void gfx_hline(gfx_t *g, int x0, int x1, int y)
{
    for (int x = x0; x <= x1; x++) gfx_pixel(g, x, y);
}

static uint16_t next_cp(const char **s)
{
    const uint8_t *p = (const uint8_t *)*s;
    if (p[0] < 0x80) { *s += 1; return p[0]; }
    if ((p[0] & 0xE0) == 0xC0 && p[1]) { *s += 2; return (uint16_t)((p[0] & 0x1F) << 6 | (p[1] & 0x3F)); }
    if ((p[0] & 0xF0) == 0xE0 && p[1] && p[2]) {
        *s += 3;
        return (uint16_t)((p[0] & 0x0F) << 12 | (p[1] & 0x3F) << 6 | (p[2] & 0x3F));
    }
    *s += 1;
    return '?';
}

static const glyph_t *find(const font_t *f, uint16_t cp)
{
    for (int i = 0; i < f->n; i++) {
        if (f->g[i].cp == cp) return &f->g[i];
    }
    return NULL;
}

int gfx_text(gfx_t *g, const font_t *f, int x, int y, const char *s)
{
    while (*s) {
        const glyph_t *gl = find(f, next_cp(&s));
        if (!gl) continue;
        int stride = (gl->w + 7) / 8;
        for (int r = 0; r < f->h; r++) {
            for (int c = 0; c < gl->w; c++) {
                if (f->bits[gl->off + r * stride + c / 8] & (0x80 >> (c & 7))) gfx_pixel(g, x + c, y + r);
            }
        }
        x += gl->w;
    }
    return x;
}

int gfx_width(const font_t *f, const char *s)
{
    int w = 0;
    while (*s) {
        const glyph_t *gl = find(f, next_cp(&s));
        if (gl) w += gl->w;
    }
    return w;
}
