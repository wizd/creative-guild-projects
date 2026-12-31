// SPDX-License-Identifier: MIT
// Debounce and gesture detection for one push button. No hardware access.
#pragma once
#include <stdbool.h>
#include <stdint.h>

#define BTN_DEBOUNCE_MS 30

typedef enum {
    BTN_EVT_NONE = 0,
    BTN_EVT_PRESS,  // debounced press edge
    BTN_EVT_CLICK,  // released before long_ms
    BTN_EVT_LONG,   // held for long_ms, sent once
    BTN_EVT_REPEAT, // auto-repeat while held (repeat_ms != 0)
} button_event_t;

typedef struct {
    uint16_t long_ms;   // hold time until LONG or until auto-repeat starts
    uint16_t repeat_ms; // 0: long-press button, otherwise auto-repeat period
    bool stable;
    bool raw;
    bool fired; // LONG or REPEAT already reported for this press
    uint32_t raw_since;
    uint32_t pressed_at;
    uint32_t last_repeat;
} button_fsm_t;

void button_fsm_init(button_fsm_t *b, uint16_t long_ms, uint16_t repeat_ms);
button_event_t button_fsm_update(button_fsm_t *b, bool pressed, uint32_t now_ms);
