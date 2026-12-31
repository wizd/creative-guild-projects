// Progress ring: four pixels fill clockwise while the colour runs green -> yellow -> red.
#pragma once
#include <stdint.h>
#include "pomo_timer.h"

#define RING_LEDS 4

typedef struct { uint8_t r, g, b; } rgb_t;

// Pure hue at full brightness: 0 = green, 500 = yellow, 1000 = red.
rgb_t progress_color(uint16_t permille);

void ring_render(rgb_t out[RING_LEDS], pomo_run_t run, uint16_t permille, uint8_t brightness_pct, int64_t now_ms);

// All pixels blink in the given colour, used while the alarm plays.
void ring_flash(rgb_t out[RING_LEDS], rgb_t color, uint8_t brightness_pct, int64_t now_ms);
