#include "clock_render.h"
#include "pixel_font.h"

static clock_rgb_t dim_color(clock_rgb_t c, uint8_t num, uint8_t den)
{
    return clock_rgb((uint8_t)(((uint16_t)c.r * num) / den),
                     (uint8_t)(((uint16_t)c.g * num) / den),
                     (uint8_t)(((uint16_t)c.b * num) / den));
}

static uint8_t display_hour(const clock_time_t *now, bool use_24h, bool *out_pm)
{
    uint8_t h = now->hour % 24u;
    if (out_pm) {
        *out_pm = (h >= 12u);
    }
    if (use_24h) {
        return h;
    }
    uint8_t h12 = h % 12u;
    return (h12 == 0u) ? 12u : h12;
}

static void draw_seconds_bar(clock_frame_t *frame,
                             int y,
                             uint8_t second,
                             clock_rgb_t active,
                             clock_rgb_t track)
{
    /* Map 0..59 seconds smoothly across 16 horizontal pixels */
    int filled = ((int)(second % 60u) * 16) / 60;
    for (int x = 0; x < 16; ++x) {
        if (x < filled) {
            clock_frame_set(frame, x, y, active);
        } else if (x == filled) {
            clock_frame_set(frame, x, y, dim_color(active, 2u, 3u));
        } else {
            clock_frame_set(frame, x, y, track);
        }
    }
}

void clock_render_digital(clock_frame_t *frame,
                          const clock_config_t *cfg,
                          const clock_time_t *now)
{
    if (!frame || !cfg || !now) {
        return;
    }

    clock_frame_clear(frame, cfg->bg_color);

    bool is_pm = false;
    uint8_t hh = display_hour(now, cfg->use_24h, &is_pm);
    uint8_t mm = now->minute % 60u;
    uint8_t ss = now->second % 60u;
    bool colon_on = !cfg->blink_colon || (now->millis < 500u);

    clock_rgb_t pri = cfg->primary_color;
    clock_rgb_t sec = cfg->secondary_color;
    clock_rgb_t subtle = dim_color(pri, 1u, 6u);

    switch (cfg->clock_style) {
        case CLOCK_STYLE_COMPACT: {
            /* Top weekday strip: 7 two-pixel bars (Mon..Sun) centered at x=1..14, y=1 */
            int mon_idx = (now->weekday == 0u) ? 6 : (int)(now->weekday - 1u);
            for (int d = 0; d < 7; ++d) {
                clock_rgb_t c = (d == mon_idx) ? sec : subtle;
                clock_frame_set(frame, 1 + d * 2, 1, c);
            }

            /* Middle HH:MM in 3x5 font: x=0..2, 4..6, colon 7..8, 9..11, 13..15 */
            pixel_font_draw_3x5(frame, 0, 5, (char)('0' + (hh / 10u)), pri);
            pixel_font_draw_3x5(frame, 4, 5, (char)('0' + (hh % 10u)), pri);
            if (colon_on) {
                clock_frame_set(frame, 7, 6, sec);
                clock_frame_set(frame, 8, 8, sec);
            }
            pixel_font_draw_3x5(frame, 9, 5, (char)('0' + (mm / 10u)), pri);
            pixel_font_draw_3x5(frame, 13, 5, (char)('0' + (mm % 10u)), pri);

            /* Bottom seconds progress bar + subtle date dot */
            if (cfg->show_seconds) {
                draw_seconds_bar(frame, 13, ss, sec, subtle);
            }
            if (!cfg->use_24h && is_pm) {
                clock_frame_set(frame, 15, 1, sec);
            }
            break;
        }

        case CLOCK_STYLE_MINIMAL: {
            /* Bold 5x7 stacked HH (y=0..6) and MM (y=9..15) for high legibility */
            pixel_font_draw_5x7(frame, 2, 0, (char)('0' + (hh / 10u)), pri);
            pixel_font_draw_5x7(frame, 9, 0, (char)('0' + (hh % 10u)), pri);

            pixel_font_draw_5x7(frame, 2, 9, (char)('0' + (mm / 10u)), sec);
            pixel_font_draw_5x7(frame, 9, 9, (char)('0' + (mm % 10u)), sec);

            if (colon_on) {
                clock_frame_set(frame, 7, 7, dim_color(sec, 2u, 3u));
                clock_frame_set(frame, 8, 7, dim_color(pri, 2u, 3u));
            }
            if (cfg->show_seconds) {
                int sdot = ((int)ss * 16) / 60;
                clock_frame_set(frame, sdot, 7, sec);
            }
            if (!cfg->use_24h && is_pm) {
                clock_frame_set(frame, 0, 0, sec);
            }
            break;
        }

        case CLOCK_STYLE_STACKED:
        default: {
            /* Signature GUILD 16 stacked 4x6 HH (top) + MM (bottom) + pulse ticks + sec bar */
            pixel_font_draw_digit_4x6(frame, 3, 1, (uint8_t)(hh / 10u), pri);
            pixel_font_draw_digit_4x6(frame, 9, 1, (uint8_t)(hh % 10u), pri);

            pixel_font_draw_digit_4x6(frame, 3, 8, (uint8_t)(mm / 10u), sec);
            pixel_font_draw_digit_4x6(frame, 9, 8, (uint8_t)(mm % 10u), sec);

            /* Side breathing/blinking tick markers */
            clock_rgb_t tick_c = colon_on ? sec : subtle;
            clock_frame_set(frame, 1, 6, tick_c);
            clock_frame_set(frame, 1, 8, tick_c);
            clock_frame_set(frame, 14, 6, tick_c);
            clock_frame_set(frame, 14, 8, tick_c);

            if (cfg->show_seconds) {
                draw_seconds_bar(frame, 15, ss, pri, subtle);
            }
            if (!cfg->use_24h && is_pm) {
                clock_frame_set(frame, 15, 0, sec);
            }
            break;
        }
    }

    /* Subtle amber corner dot if NTP has not synced yet */
    if (!now->time_valid) {
        clock_rgb_t warn = ((now->millis / 250u) & 1u) ? clock_rgb(255u, 64u, 0u)
                                                       : clock_rgb(64u, 16u, 0u);
        clock_frame_set(frame, 0, 0, warn);
    }
}

void clock_render_overlay(clock_frame_t *frame,
                          clock_overlay_t overlay,
                          uint8_t progress_pct,
                          uint32_t tick_ms)
{
    if (!frame || overlay == CLOCK_OVERLAY_NONE) {
        return;
    }

    clock_frame_clear(frame, clock_rgb(0u, 0u, 0u));

    switch (overlay) {
        case CLOCK_OVERLAY_AP_MODE: {
            /* Cyan "AP" + animated WiFi signal arcs at bottom */
            pixel_font_draw_str_3x5(frame, 4, 2, "AP", clock_rgb(0u, 220u, 255u));
            uint32_t phase = (tick_ms / 350u) % 4u;
            clock_rgb_t dot = clock_rgb(255u, 170u, 0u);
            clock_rgb_t arc = clock_rgb(0u, 190u, 255u);
            clock_rgb_t dim = clock_rgb(16u, 48u, 64u);

            clock_frame_set(frame, 7, 13, dot);
            clock_frame_set(frame, 8, 13, dot);

            clock_rgb_t a1 = (phase >= 1u) ? arc : dim;
            clock_frame_set(frame, 6, 11, a1);
            clock_frame_set(frame, 7, 11, a1);
            clock_frame_set(frame, 8, 11, a1);
            clock_frame_set(frame, 9, 11, a1);

            clock_rgb_t a2 = (phase >= 2u) ? arc : dim;
            for (int x = 5; x <= 10; ++x) {
                clock_frame_set(frame, x, 9, a2);
            }
            clock_frame_set(frame, 4, 10, a2);
            clock_frame_set(frame, 11, 10, a2);
            break;
        }

        case CLOCK_OVERLAY_WIFI_CONNECTING: {
            pixel_font_draw_str_3x5(frame, 2, 2, "NET", clock_rgb(48u, 220u, 140u));
            int pos = (int)((tick_ms / 90u) % 12u);
            for (int i = 0; i < 4; ++i) {
                int x = 2 + ((pos + i) % 12);
                uint8_t v = (uint8_t)(60u + i * 60u);
                clock_frame_set(frame, x, 11, clock_rgb(0u, v, 255u));
                clock_frame_set(frame, x, 12, clock_rgb(0u, v, 255u));
            }
            break;
        }

        case CLOCK_OVERLAY_OTA_PROGRESS: {
            uint8_t pct = (progress_pct > 100u) ? 100u : progress_pct;
            pixel_font_draw_str_3x5(frame, 2, 2, "OTA", clock_rgb(255u, 160u, 32u));

            /* Framed progress bar y=9..13 */
            clock_rgb_t border = clock_rgb(60u, 80u, 110u);
            for (int x = 0; x < 16; ++x) {
                clock_frame_set(frame, x, 9, border);
                clock_frame_set(frame, x, 13, border);
            }
            clock_frame_set(frame, 0, 10, border);
            clock_frame_set(frame, 0, 11, border);
            clock_frame_set(frame, 0, 12, border);
            clock_frame_set(frame, 15, 10, border);
            clock_frame_set(frame, 15, 11, border);
            clock_frame_set(frame, 15, 12, border);

            int fill_cols = ((int)pct * 14) / 100;
            for (int x = 0; x < fill_cols; ++x) {
                clock_rgb_t bar = (pct >= 100u) ? clock_rgb(32u, 255u, 96u)
                                                : clock_rgb(32u, 210u, 255u);
                clock_frame_set(frame, 1 + x, 10, bar);
                clock_frame_set(frame, 1 + x, 11, bar);
                clock_frame_set(frame, 1 + x, 12, bar);
            }
            break;
        }

        default:
            break;
    }
}
