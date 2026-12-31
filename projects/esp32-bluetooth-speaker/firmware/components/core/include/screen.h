// SPDX-License-Identifier: MIT
// Composes the OLED picture from the application state. No hardware access.
#pragma once
#include <stdbool.h>
#include <stdint.h>

#include "canvas.h"

#define SCREEN_TEXT_MAX 128

typedef enum {
    LINK_IDLE = 0,
    LINK_PAIRING,
    LINK_SEARCHING,
    LINK_CONNECTED,
} link_state_t;

typedef struct {
    link_state_t link;
    bool playing;
    bool speaker_on; // false: only the line output is active
    bool charging;
    bool low_battery;
    uint8_t battery_percent;
    uint8_t volume; // 0..127
    const char *device_name;
    char title[SCREEN_TEXT_MAX];
    char artist[SCREEN_TEXT_MAX];
    uint32_t track_since_ms; // restarts the scroll on a new track
} screen_model_t;

void screen_render(canvas_t *c, const font_t *f, const screen_model_t *m, uint32_t now_ms);
