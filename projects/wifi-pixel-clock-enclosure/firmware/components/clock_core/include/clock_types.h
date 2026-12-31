#ifndef GUILD16_CLOCK_TYPES_H
#define GUILD16_CLOCK_TYPES_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define CLOCK_MATRIX_W         16u
#define CLOCK_MATRIX_H         16u
#define CLOCK_LED_COUNT        (CLOCK_MATRIX_W * CLOCK_MATRIX_H)
#define CLOCK_TZ_MAX_LEN       48u
#define CLOCK_NTP_MAX_LEN      64u
#define CLOCK_HEX_FRAME_LEN    (CLOCK_LED_COUNT * 6u) /* 1536 hex chars */

/* Enclosure 5V/3A power budget safety limits (from GUILD 16 mechanical spec) */
#define CLOCK_CURRENT_MIN_MA   300u
#define CLOCK_CURRENT_DEF_MA   1800u
#define CLOCK_CURRENT_MAX_MA   2400u

typedef struct {
    uint8_t r;
    uint8_t g;
    uint8_t b;
} clock_rgb_t;

typedef struct {
    clock_rgb_t pixels[CLOCK_LED_COUNT]; /* Row-major logical frame: y * 16 + x */
} clock_frame_t;

typedef enum {
    CLOCK_MODE_DIGITAL = 0,
    CLOCK_MODE_ANIMATION = 1,
    CLOCK_MODE_CUSTOM = 2,
    CLOCK_MODE_COUNT
} clock_mode_t;

typedef enum {
    CLOCK_STYLE_STACKED = 0,   /* Large 2-row HH / MM + blinking colon + bottom seconds bar */
    CLOCK_STYLE_COMPACT = 1,   /* Single-row HH:MM + date bar + seconds ticker */
    CLOCK_STYLE_MINIMAL = 2,   /* Clean big digits + subtle corner AM/PM & sync dot */
    CLOCK_STYLE_COUNT
} clock_style_t;

typedef enum {
    CLOCK_ANIM_RAINBOW = 0,    /* Diagonal smooth HSV rainbow wave */
    CLOCK_ANIM_PLASMA = 1,     /* Retro sine-table plasma field */
    CLOCK_ANIM_MATRIX = 2,     /* Green digital rain columns */
    CLOCK_ANIM_FIRE = 3,       /* Cozy procedural pixel fireplace */
    CLOCK_ANIM_STARFIELD = 4,  /* Twinkling night sky */
    CLOCK_ANIM_HEARTBEAT = 5,  /* Pulsing pixel heart */
    CLOCK_ANIM_COUNT
} clock_anim_t;

typedef enum {
    MATRIX_ORIGIN_TOP_LEFT = 0,
    MATRIX_ORIGIN_TOP_RIGHT = 1,
    MATRIX_ORIGIN_BOTTOM_LEFT = 2,
    MATRIX_ORIGIN_BOTTOM_RIGHT = 3
} matrix_origin_t;

typedef struct {
    bool serpentine;          /* true = zigzag rows (typical 16x16 WS2812B panel) */
    bool vertical_major;      /* false = row-major, true = column-major */
    matrix_origin_t origin;   /* Physical LED 0 corner when viewing front face */
    uint8_t rotation_90;      /* 0, 1 (90° CW), 2 (180°), 3 (270° CW) */
} matrix_layout_t;

typedef struct {
    clock_mode_t mode;
    clock_style_t clock_style;
    clock_anim_t anim_id;
    uint8_t brightness;       /* 5..255, default 76 (~30% safe thermal/power default) */
    uint16_t max_current_ma;  /* Software current cap in mA (300..2400, default 1800) */
    clock_rgb_t primary_color;
    clock_rgb_t secondary_color;
    clock_rgb_t bg_color;
    bool use_24h;
    bool show_seconds;
    bool blink_colon;
    uint8_t anim_speed;       /* 1..10, default 5 */
    matrix_layout_t layout;
    char tz_posix[CLOCK_TZ_MAX_LEN];
    char ntp_server[CLOCK_NTP_MAX_LEN];
} clock_config_t;

typedef struct {
    uint8_t hour;             /* 0..23 */
    uint8_t minute;           /* 0..59 */
    uint8_t second;           /* 0..59 */
    uint16_t millis;          /* 0..999 */
    uint8_t month;            /* 1..12 */
    uint8_t day;              /* 1..31 */
    uint8_t weekday;          /* 0=Sun..6=Sat */
    bool time_valid;          /* true once NTP has synced */
} clock_time_t;

typedef enum {
    CLOCK_OVERLAY_NONE = 0,
    CLOCK_OVERLAY_AP_MODE = 1,
    CLOCK_OVERLAY_WIFI_CONNECTING = 2,
    CLOCK_OVERLAY_OTA_PROGRESS = 3
} clock_overlay_t;

static inline clock_rgb_t clock_rgb(uint8_t r, uint8_t g, uint8_t b)
{
    clock_rgb_t c = {r, g, b};
    return c;
}

static inline void clock_frame_clear(clock_frame_t *frame, clock_rgb_t bg)
{
    if (!frame) {
        return;
    }
    for (size_t i = 0; i < CLOCK_LED_COUNT; ++i) {
        frame->pixels[i] = bg;
    }
}

static inline void clock_frame_set(clock_frame_t *frame, int x, int y, clock_rgb_t c)
{
    if (!frame || x < 0 || x >= (int)CLOCK_MATRIX_W || y < 0 || y >= (int)CLOCK_MATRIX_H) {
        return;
    }
    frame->pixels[(size_t)y * CLOCK_MATRIX_W + (size_t)x] = c;
}

static inline clock_rgb_t clock_frame_get(const clock_frame_t *frame, int x, int y)
{
    if (!frame || x < 0 || x >= (int)CLOCK_MATRIX_W || y < 0 || y >= (int)CLOCK_MATRIX_H) {
        return clock_rgb(0, 0, 0);
    }
    return frame->pixels[(size_t)y * CLOCK_MATRIX_W + (size_t)x];
}

void clock_config_init_default(clock_config_t *cfg);
void clock_config_clamp(clock_config_t *cfg);

#ifdef __cplusplus
}
#endif

#endif /* GUILD16_CLOCK_TYPES_H */
