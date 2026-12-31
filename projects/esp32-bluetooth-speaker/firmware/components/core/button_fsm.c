// SPDX-License-Identifier: MIT
#include "button_fsm.h"

void button_fsm_init(button_fsm_t *b, uint16_t long_ms, uint16_t repeat_ms)
{
    *b = (button_fsm_t){.long_ms = long_ms, .repeat_ms = repeat_ms};
}

button_event_t button_fsm_update(button_fsm_t *b, bool pressed, uint32_t now_ms)
{
    if (pressed != b->raw) {
        b->raw = pressed;
        b->raw_since = now_ms;
    }
    if (b->raw != b->stable && now_ms - b->raw_since >= BTN_DEBOUNCE_MS) {
        b->stable = b->raw;
        if (b->stable) {
            b->pressed_at = now_ms;
            b->fired = false;
            return BTN_EVT_PRESS;
        }
        return b->fired ? BTN_EVT_NONE : BTN_EVT_CLICK;
    }
    if (!b->stable || now_ms - b->pressed_at < b->long_ms) {
        return BTN_EVT_NONE;
    }
    if (!b->fired) {
        b->fired = true;
        b->last_repeat = now_ms;
        return b->repeat_ms ? BTN_EVT_REPEAT : BTN_EVT_LONG;
    }
    if (b->repeat_ms && now_ms - b->last_repeat >= b->repeat_ms) {
        b->last_repeat = now_ms;
        return BTN_EVT_REPEAT;
    }
    return BTN_EVT_NONE;
}
