#include "oled_ui.h"

#include <string.h>

void ps_oled_clear(ps_oled_fb_t *oled) {
    memset(oled->fb, 0, sizeof(oled->fb));
}

void ps_oled_set_pixel(ps_oled_fb_t *oled, int x, int y, bool on) {
    if (x < 0 || x >= PS_OLED_W || y < 0 || y >= PS_OLED_H) return;
    int idx = (y >> 3) * PS_OLED_W + x;
    uint8_t mask = (uint8_t)(1u << (y & 7));
    if (on) {
        oled->fb[idx] |= mask;
    } else {
        oled->fb[idx] &= (uint8_t)~mask;
    }
}

static void draw_rect(ps_oled_fb_t *oled, int x0, int y0, int w, int h, bool fill) {
    for (int y = y0; y < y0 + h; ++y) {
        for (int x = x0; x < x0 + w; ++x) {
            if (fill || x == x0 || x == x0 + w - 1 || y == y0 || y == y0 + h - 1) {
                ps_oled_set_pixel(oled, x, y, true);
            }
        }
    }
}

void ps_oled_render_frame(ps_oled_fb_t *oled, const ps_sequencer_t *seq, const ps_dsp_t *dsp, uint8_t selected_track) {
    ps_oled_clear(oled);

    /* Top bar: Play indicator + Track selection pills + Cutoff/Reso mini-meters */
    if (seq->playing) {
        for (int r = 0; r < 7; ++r) {
            int span = r < 4 ? (r + 1) : (7 - r);
            for (int c = 0; c < span; ++c) {
                ps_oled_set_pixel(oled, 2 + c, 2 + r, true);
            }
        }
    } else {
        draw_rect(oled, 2, 2, 6, 6, true);
    }

    for (uint8_t t = 0; t < PS_NUM_TRACKS; ++t) {
        draw_rect(oled, 14 + t * 14, 2, 11, 7, t == selected_track);
    }

    /* Cutoff & Resonance bar gauges on top right */
    int cut_w = (int)(dsp->master_cutoff * 24.0f);
    int res_w = (int)(dsp->master_reso * 24.0f);
    draw_rect(oled, 76, 2, 24, 3, false);
    draw_rect(oled, 76, 2, cut_w > 0 ? cut_w : 1, 3, true);
    draw_rect(oled, 102, 2, 24, 3, false);
    draw_rect(oled, 102, 2, res_w > 0 ? res_w : 1, 3, true);

    /* Divider line */
    for (int x = 0; x < PS_OLED_W; ++x) ps_oled_set_pixel(oled, x, 11, true);

    /* Real-time Waveform Oscilloscope (y = 14 .. 44, center = 29) */
    int prev_y = 29;
    for (int x = 0; x < PS_OLED_W; ++x) {
        uint8_t idx = (uint8_t)((dsp->scope_pos + x) & 127u);
        float sample = dsp->scope_buf[idx];
        int y = 29 - (int)(sample * 14.0f);
        if (y < 14) y = 14;
        if (y > 44) y = 44;
        int y0 = prev_y < y ? prev_y : y;
        int y1 = prev_y > y ? prev_y : y;
        for (int yy = y0; yy <= y1; ++yy) {
            ps_oled_set_pixel(oled, x, yy, true);
        }
        prev_y = y;
    }

    /* Bottom 16-Step Sequencer Grid for selected track (y = 49 .. 62) */
    uint8_t trk = selected_track < PS_NUM_TRACKS ? selected_track : 0;
    for (int s = 0; s < PS_NUM_STEPS; ++s) {
        int sx = 2 + s * 8;
        bool active = seq->pattern.steps[trk][s].active;
        bool cur = seq->playing && (seq->current_step == s);
        draw_rect(oled, sx, 51, 6, 10, active);
        if (cur) {
            draw_rect(oled, sx, 48, 6, 2, true);
        }
    }
}
