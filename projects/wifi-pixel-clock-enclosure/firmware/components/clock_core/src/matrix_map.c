#include "matrix_map.h"

#include <string.h>

void clock_config_init_default(clock_config_t *cfg)
{
    if (!cfg) {
        return;
    }
    memset(cfg, 0, sizeof(*cfg));
    cfg->mode = CLOCK_MODE_DIGITAL;
    cfg->clock_style = CLOCK_STYLE_STACKED;
    cfg->anim_id = CLOCK_ANIM_RAINBOW;
    cfg->brightness = 76u; /* ~30% safe thermal/power default */
    cfg->max_current_ma = CLOCK_CURRENT_DEF_MA;
    cfg->primary_color = clock_rgb(32u, 224u, 255u);   /* Cyan */
    cfg->secondary_color = clock_rgb(255u, 148u, 48u); /* Warm Amber */
    cfg->bg_color = clock_rgb(0u, 0u, 0u);
    cfg->use_24h = true;
    cfg->show_seconds = true;
    cfg->blink_colon = true;
    cfg->anim_speed = 5u;

    /* Most common 16x16 rigid WS2812B panel: serpentine starting top-left */
    cfg->layout.serpentine = true;
    cfg->layout.vertical_major = false;
    cfg->layout.origin = MATRIX_ORIGIN_TOP_LEFT;
    cfg->layout.rotation_90 = 0u;

    strncpy(cfg->tz_posix, "CST-8", sizeof(cfg->tz_posix) - 1u);
    strncpy(cfg->ntp_server, "ntp.aliyun.com", sizeof(cfg->ntp_server) - 1u);
}

void clock_config_clamp(clock_config_t *cfg)
{
    if (!cfg) {
        return;
    }
    if ((unsigned)cfg->mode >= (unsigned)CLOCK_MODE_COUNT) {
        cfg->mode = CLOCK_MODE_DIGITAL;
    }
    if ((unsigned)cfg->clock_style >= (unsigned)CLOCK_STYLE_COUNT) {
        cfg->clock_style = CLOCK_STYLE_STACKED;
    }
    if ((unsigned)cfg->anim_id >= (unsigned)CLOCK_ANIM_COUNT) {
        cfg->anim_id = CLOCK_ANIM_RAINBOW;
    }
    if (cfg->brightness < 5u) {
        cfg->brightness = 5u;
    }
    if (cfg->max_current_ma < CLOCK_CURRENT_MIN_MA) {
        cfg->max_current_ma = CLOCK_CURRENT_MIN_MA;
    }
    if (cfg->max_current_ma > CLOCK_CURRENT_MAX_MA) {
        cfg->max_current_ma = CLOCK_CURRENT_MAX_MA;
    }
    if (cfg->anim_speed < 1u) {
        cfg->anim_speed = 1u;
    }
    if (cfg->anim_speed > 10u) {
        cfg->anim_speed = 10u;
    }
    cfg->layout.rotation_90 &= 3u;
    if ((unsigned)cfg->layout.origin > (unsigned)MATRIX_ORIGIN_BOTTOM_RIGHT) {
        cfg->layout.origin = MATRIX_ORIGIN_TOP_LEFT;
    }
    cfg->tz_posix[CLOCK_TZ_MAX_LEN - 1u] = '\0';
    cfg->ntp_server[CLOCK_NTP_MAX_LEN - 1u] = '\0';
    if (cfg->tz_posix[0] == '\0') {
        strncpy(cfg->tz_posix, "CST-8", sizeof(cfg->tz_posix) - 1u);
    }
    if (cfg->ntp_server[0] == '\0') {
        strncpy(cfg->ntp_server, "ntp.aliyun.com", sizeof(cfg->ntp_server) - 1u);
    }
}

uint16_t matrix_xy_to_index(uint8_t x, uint8_t y, const matrix_layout_t *layout)
{
    uint8_t lx = x % CLOCK_MATRIX_W;
    uint8_t ly = y % CLOCK_MATRIX_H;

    uint8_t rot = layout ? (layout->rotation_90 & 3u) : 0u;
    uint8_t rx = lx;
    uint8_t ry = ly;

    /* Rotate logical front-view coordinates into panel-local coordinates */
    switch (rot) {
        case 1u: /* 90 deg CW */
            rx = (uint8_t)(CLOCK_MATRIX_H - 1u - ly);
            ry = lx;
            break;
        case 2u: /* 180 deg */
            rx = (uint8_t)(CLOCK_MATRIX_W - 1u - lx);
            ry = (uint8_t)(CLOCK_MATRIX_H - 1u - ly);
            break;
        case 3u: /* 270 deg CW */
            rx = ly;
            ry = (uint8_t)(CLOCK_MATRIX_W - 1u - lx);
            break;
        default:
            break;
    }

    matrix_origin_t origin = layout ? layout->origin : MATRIX_ORIGIN_TOP_LEFT;
    if (origin == MATRIX_ORIGIN_TOP_RIGHT || origin == MATRIX_ORIGIN_BOTTOM_RIGHT) {
        rx = (uint8_t)(CLOCK_MATRIX_W - 1u - rx);
    }
    if (origin == MATRIX_ORIGIN_BOTTOM_LEFT || origin == MATRIX_ORIGIN_BOTTOM_RIGHT) {
        ry = (uint8_t)(CLOCK_MATRIX_H - 1u - ry);
    }

    bool vertical = layout ? layout->vertical_major : false;
    bool serpentine = layout ? layout->serpentine : true;

    uint8_t major = vertical ? rx : ry;
    uint8_t minor = vertical ? ry : rx;
    uint8_t span = vertical ? CLOCK_MATRIX_H : CLOCK_MATRIX_W;

    if (serpentine && ((major & 1u) != 0u)) {
        minor = (uint8_t)(span - 1u - minor);
    }

    return (uint16_t)((uint16_t)major * (uint16_t)span + (uint16_t)minor);
}

void matrix_remap_frame(const clock_frame_t *logical_frame,
                        clock_rgb_t *physical_out,
                        const matrix_layout_t *layout)
{
    if (!logical_frame || !physical_out) {
        return;
    }
    for (uint8_t y = 0; y < CLOCK_MATRIX_H; ++y) {
        for (uint8_t x = 0; x < CLOCK_MATRIX_W; ++x) {
            uint16_t phys_idx = matrix_xy_to_index(x, y, layout);
            physical_out[phys_idx] = logical_frame->pixels[(size_t)y * CLOCK_MATRIX_W + x];
        }
    }
}
