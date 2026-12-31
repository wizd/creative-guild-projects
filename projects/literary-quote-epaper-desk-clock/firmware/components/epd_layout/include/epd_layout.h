#ifndef QUOTECLOCK_EPD_LAYOUT_H
#define QUOTECLOCK_EPD_LAYOUT_H

#include "quote_store.h"
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define QC_EPD_WIDTH   400
#define QC_EPD_HEIGHT  300
#define QC_EPD_FB_SIZE ((QC_EPD_WIDTH * QC_EPD_HEIGHT) / 8) /* 15,000 bytes */

typedef enum {
    QC_FONT_SMALL = 0,
    QC_FONT_MEDIUM = 1,
    QC_FONT_LARGE = 2
} qc_font_size_t;

#define QC_MAX_LINES 10

typedef struct {
    uint16_t start_byte;
    uint16_t len_byte;
    uint16_t width_px;
    bool has_highlight;
    uint16_t hl_x_start;
    uint16_t hl_x_width;
} qc_line_span_t;

typedef struct {
    qc_font_size_t resolved_size;
    uint8_t line_count;
    uint16_t line_height_px;
    bool clipped;
    qc_line_span_t lines[QC_MAX_LINES];
} qc_layout_t;

void qc_fb_clear(uint8_t *fb, bool white);
void qc_fb_set_pixel(uint8_t *fb, int x, int y, bool black);
bool qc_fb_get_pixel(const uint8_t *fb, int x, int y);
void qc_fb_draw_rect(uint8_t *fb, int x, int y, int w, int h, bool filled, bool black);
void qc_fb_draw_hline(uint8_t *fb, int x, int y, int w, bool black);

/* Adaptive UTF-8 line wrapper (handles Latin words + 3-byte CJK codepoints + time-phrase highlight bounds). */
int qc_layout_quote(const qc_quote_t *q, qc_font_size_t requested, uint16_t max_width_px, uint16_t max_height_px, qc_layout_t *out);

/* Render complete 400x300 1-bit chrome + time + adaptive highlight boxes + status icons into framebuffer. */
int qc_render_frame_1bit(
    uint8_t *fb,
    uint8_t hour,
    uint8_t minute,
    const qc_quote_t *q,
    qc_font_size_t font_size,
    uint8_t battery_pct,
    bool wifi_ok,
    qc_layout_t *out_layout
);

#ifdef __cplusplus
}
#endif

#endif /* QUOTECLOCK_EPD_LAYOUT_H */
