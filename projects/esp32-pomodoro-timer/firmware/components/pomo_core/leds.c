#include "pomo_leds.h"

rgb_t progress_color(uint16_t permille)
{
    if (permille > 1000)
        permille = 1000;
    if (permille <= 500)
        return (rgb_t){permille * 255 / 500, 255, 0};
    return (rgb_t){255, (1000 - permille) * 255 / 500, 0};
}

// level is linear 0..1000; squaring it makes fades look even to the eye
static rgb_t scale(rgb_t c, uint32_t level, uint8_t brightness_pct)
{
    uint32_t k = level * level / 1000 * brightness_pct; // 0..100000
    return (rgb_t){c.r * k / 100000, c.g * k / 100000, c.b * k / 100000};
}

void ring_render(rgb_t out[RING_LEDS], pomo_run_t run, uint16_t permille, uint8_t brightness_pct, int64_t now_ms)
{
    rgb_t color = progress_color(permille);
    uint32_t breath = 1000;
    if (run == POMO_PAUSED) {
        uint32_t t = now_ms % 2400;
        breath = 300 + (t < 1200 ? t : 2400 - t) * 700 / 1200;
    }
    for (int i = 0; i < RING_LEDS; i++) {
        int32_t fill = (int32_t)permille * RING_LEDS - i * 1000;
        uint32_t level = fill < 0 ? 0 : fill > 1000 ? 1000 : fill;
        if (level < 250) // keep the unlit part of the ring faintly visible
            level = 250;
        out[i] = scale(color, level * breath / 1000, brightness_pct);
    }
}

void ring_flash(rgb_t out[RING_LEDS], rgb_t color, uint8_t brightness_pct, int64_t now_ms)
{
    uint32_t level = now_ms / 250 % 2 ? 0 : 1000;
    for (int i = 0; i < RING_LEDS; i++)
        out[i] = scale(color, level, brightness_pct);
}
