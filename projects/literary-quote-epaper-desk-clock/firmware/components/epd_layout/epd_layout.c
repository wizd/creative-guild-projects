#include "epd_layout.h"
#include <string.h>

void qc_fb_clear(uint8_t *fb, bool white) {
    if (!fb) return;
    memset(fb, white ? 0xFF : 0x00, QC_EPD_FB_SIZE);
}

void qc_fb_set_pixel(uint8_t *fb, int x, int y, bool black) {
    if (!fb || x < 0 || x >= QC_EPD_WIDTH || y < 0 || y >= QC_EPD_HEIGHT) return;
    size_t idx = (size_t)y * (QC_EPD_WIDTH / 8) + (size_t)(x >> 3);
    uint8_t mask = (uint8_t)(0x80u >> (x & 7));
    if (black) {
        fb[idx] &= (uint8_t)~mask;
    } else {
        fb[idx] |= mask;
    }
}

bool qc_fb_get_pixel(const uint8_t *fb, int x, int y) {
    if (!fb || x < 0 || x >= QC_EPD_WIDTH || y < 0 || y >= QC_EPD_HEIGHT) return false;
    size_t idx = (size_t)y * (QC_EPD_WIDTH / 8) + (size_t)(x >> 3);
    uint8_t mask = (uint8_t)(0x80u >> (x & 7));
    return (fb[idx] & mask) == 0; /* true == black ink */
}

void qc_fb_draw_hline(uint8_t *fb, int x, int y, int w, bool black) {
    for (int i = 0; i < w; ++i) {
        qc_fb_set_pixel(fb, x + i, y, black);
    }
}

void qc_fb_draw_rect(uint8_t *fb, int x, int y, int w, int h, bool filled, bool black) {
    if (w <= 0 || h <= 0) return;
    if (filled) {
        for (int dy = 0; dy < h; ++dy) {
            qc_fb_draw_hline(fb, x, y + dy, w, black);
        }
    } else {
        qc_fb_draw_hline(fb, x, y, w, black);
        qc_fb_draw_hline(fb, x, y + h - 1, w, black);
        for (int dy = 0; dy < h; ++dy) {
            qc_fb_set_pixel(fb, x, y + dy, black);
            qc_fb_set_pixel(fb, x + w - 1, y + dy, black);
        }
    }
}

static size_t utf8_char_len(uint8_t b) {
    if ((b & 0x80u) == 0x00u) return 1;
    if ((b & 0xE0u) == 0xC0u) return 2;
    if ((b & 0xF0u) == 0xE0u) return 3;
    if ((b & 0xF8u) == 0xF0u) return 4;
    return 1;
}

static uint16_t glyph_advance_px(size_t char_bytes, qc_font_size_t fsz) {
    static const uint16_t latin_w[3] = {8, 10, 12};
    static const uint16_t cjk_w[3]   = {16, 20, 24};
    return (char_bytes >= 3) ? cjk_w[fsz] : latin_w[fsz];
}

static uint16_t line_height_for(qc_font_size_t fsz) {
    static const uint16_t lh[3] = {22, 28, 34};
    return lh[fsz];
}

static int try_wrap(const qc_quote_t *q, qc_font_size_t fsz, uint16_t max_w, qc_layout_t *out) {
    memset(out, 0, sizeof(*out));
    out->resolved_size = fsz;
    out->line_height_px = line_height_for(fsz);

    const char *s = q->quote;
    size_t total = strlen(s);
    size_t pos = 0;

    while (pos < total && out->line_count < QC_MAX_LINES) {
        while (pos < total && s[pos] == ' ') pos++;
        if (pos >= total) break;

        size_t line_start = pos;
        size_t last_break = pos;
        uint16_t last_break_w = 0;
        uint16_t cur_w = 0;

        while (pos < total) {
            size_t clen = utf8_char_len((uint8_t)s[pos]);
            if (pos + clen > total) clen = total - pos;
            uint16_t gw = glyph_advance_px(clen, fsz);
            if (cur_w + gw > max_w && pos > line_start) {
                if (last_break > line_start) {
                    pos = last_break;
                    cur_w = last_break_w;
                }
                break;
            }
            cur_w += gw;
            pos += clen;
            if (clen >= 3 || s[pos - 1] == ' ') {
                last_break = pos;
                last_break_w = cur_w;
            }
        }

        size_t line_end = pos;
        while (line_end > line_start && s[line_end - 1] == ' ') {
            line_end--;
            cur_w = (cur_w >= glyph_advance_px(1, fsz)) ? (uint16_t)(cur_w - glyph_advance_px(1, fsz)) : 0;
        }

        qc_line_span_t *ln = &out->lines[out->line_count++];
        ln->start_byte = (uint16_t)line_start;
        ln->len_byte = (uint16_t)(line_end - line_start);
        ln->width_px = cur_w;

        /* Compute highlight X span intersection on this line */
        if (q->hl_start_byte != QC_HL_NONE && q->hl_len_byte > 0) {
            size_t hl_s = q->hl_start_byte;
            size_t hl_e = hl_s + q->hl_len_byte;
            size_t ov_s = (hl_s > line_start) ? hl_s : line_start;
            size_t ov_e = (hl_e < line_end) ? hl_e : line_end;
            if (ov_s < ov_e) {
                ln->has_highlight = true;
                uint16_t x_off = 0;
                uint16_t x_wid = 0;
                size_t p = line_start;
                while (p < line_end) {
                    size_t clen = utf8_char_len((uint8_t)s[p]);
                    if (p + clen > line_end) clen = line_end - p;
                    uint16_t gw = glyph_advance_px(clen, fsz);
                    if (p < ov_s) {
                        x_off += gw;
                    } else if (p < ov_e) {
                        x_wid += gw;
                    }
                    p += clen;
                }
                ln->hl_x_start = x_off;
                ln->hl_x_width = x_wid;
            }
        }
    }

    return (pos < total) ? 1 : 0; /* 1 == overflowed QC_MAX_LINES */
}

int qc_layout_quote(const qc_quote_t *q, qc_font_size_t requested, uint16_t max_width_px, uint16_t max_height_px, qc_layout_t *out) {
    if (!q || !out || max_width_px == 0 || max_height_px == 0) return -1;
    for (int f = (int)requested; f >= (int)QC_FONT_SMALL; --f) {
        int ov = try_wrap(q, (qc_font_size_t)f, max_width_px, out);
        uint32_t total_h = (uint32_t)out->line_count * out->line_height_px;
        if (!ov && total_h <= max_height_px) {
            out->clipped = false;
            return 0;
        }
    }
    out->clipped = true;
    return 0;
}

/* Crisp 7-segment large numeral renderer for 400x300 e-paper clock header */
static void draw_big_digit(uint8_t *fb, int x, int y, int digit) {
    static const uint8_t segs[10] = {
        0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F
    };
    if (digit < 0 || digit > 9) return;
    uint8_t m = segs[digit];
    if (m & 0x01) qc_fb_draw_rect(fb, x + 3, y, 20, 4, true, true);       /* A */
    if (m & 0x02) qc_fb_draw_rect(fb, x + 23, y + 3, 4, 18, true, true);  /* B */
    if (m & 0x04) qc_fb_draw_rect(fb, x + 23, y + 25, 4, 18, true, true); /* C */
    if (m & 0x08) qc_fb_draw_rect(fb, x + 3, y + 43, 20, 4, true, true);  /* D */
    if (m & 0x10) qc_fb_draw_rect(fb, x, y + 25, 4, 18, true, true);      /* E */
    if (m & 0x20) qc_fb_draw_rect(fb, x, y + 3, 4, 18, true, true);       /* F */
    if (m & 0x40) qc_fb_draw_rect(fb, x + 3, y + 21, 20, 4, true, true);  /* G */
}

int qc_render_frame_1bit(
    uint8_t *fb,
    uint8_t hour,
    uint8_t minute,
    const qc_quote_t *q,
    qc_font_size_t font_size,
    uint8_t battery_pct,
    bool wifi_ok,
    qc_layout_t *out_layout
) {
    if (!fb || !q) return -1;
    qc_fb_clear(fb, true);

    /* Book-page outer border */
    qc_fb_draw_rect(fb, 8, 8, QC_EPD_WIDTH - 16, QC_EPD_HEIGHT - 16, false, true);

    /* Top-right battery icon */
    qc_fb_draw_rect(fb, 360, 14, 22, 10, false, true);
    qc_fb_draw_rect(fb, 382, 17, 2, 4, true, true);
    int fill_w = (18 * (battery_pct > 100 ? 100 : battery_pct)) / 100;
    if (fill_w > 0) qc_fb_draw_rect(fb, 362, 16, fill_w, 6, true, true);
    if (wifi_ok) {
        qc_fb_draw_rect(fb, 346, 22, 3, 3, true, true);
        qc_fb_draw_hline(fb, 343, 18, 9, true);
    }

    /* Centered HH:MM clock header */
    draw_big_digit(fb, 126, 24, hour / 10);
    draw_big_digit(fb, 160, 24, hour % 10);
    qc_fb_draw_rect(fb, 197, 36, 5, 5, true, true);
    qc_fb_draw_rect(fb, 197, 52, 5, 5, true, true);
    draw_big_digit(fb, 212, 24, minute / 10);
    draw_big_digit(fb, 246, 24, minute % 10);

    /* Ornamental rule under clock */
    qc_fb_draw_hline(fb, 92, 86, 100, true);
    qc_fb_draw_rect(fb, 198, 84, 5, 5, true, true);
    qc_fb_draw_hline(fb, 208, 86, 100, true);

    /* Adaptive quote layout & highlight pill geometry */
    qc_layout_t layout = {0};
    qc_layout_quote(q, font_size, 344, 136, &layout);
    int total_h = (int)layout.line_count * layout.line_height_px;
    int start_y = 100 + ((136 - total_h) > 0 ? (136 - total_h) / 2 : 0);

    for (uint8_t i = 0; i < layout.line_count; ++i) {
        const qc_line_span_t *ln = &layout.lines[i];
        int lx = (QC_EPD_WIDTH - (int)ln->width_px) / 2;
        int ly = start_y + i * (int)layout.line_height_px;
        if (ln->has_highlight && ln->hl_x_width > 0) {
            /* Solid inverted ink highlight pill for the time phrase */
            qc_fb_draw_rect(fb, lx + (int)ln->hl_x_start - 2, ly - 2, (int)ln->hl_x_width + 4, (int)layout.line_height_px - 4, true, true);
        }
        /* Baseline stroke representing rendered glyph span (ESP-IDF target pairs with LVGL/u8g2 bitmap font blitter) */
        qc_fb_draw_hline(fb, lx, ly + (int)layout.line_height_px - 6, (int)ln->width_px, true);
    }

    /* Footer divider */
    qc_fb_draw_hline(fb, 160, 246, 80, true);

    if (out_layout) {
        *out_layout = layout;
    }
    return 0;
}
