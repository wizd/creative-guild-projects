#include "debounce.h"
#include <string.h>

void btn_debounce_init(btn_debounce_t *btn, uint16_t debounce_ms, uint16_t long_press_ms) {
    memset(btn, 0, sizeof(*btn));
    btn->debounce_ms = debounce_ms;
    btn->long_press_ms = long_press_ms;
}

btn_event_t btn_debounce_update(btn_debounce_t *btn, bool raw_pressed, uint32_t now_ms) {
    if (raw_pressed != btn->last_raw) {
        btn->last_raw = raw_pressed;
        btn->last_change_ms = now_ms;
    }

    if ((now_ms - btn->last_change_ms) >= btn->debounce_ms) {
        if (raw_pressed != btn->stable_pressed) {
            btn->stable_pressed = raw_pressed;
            if (btn->stable_pressed) {
                btn->pressed_since_ms = now_ms;
                btn->long_fired = false;
            } else {
                if (!btn->long_fired) {
                    return BTN_EVENT_SHORT_PRESS;
                }
            }
        }
    }

    if (btn->stable_pressed && !btn->long_fired) {
        if ((now_ms - btn->pressed_since_ms) >= btn->long_press_ms) {
            btn->long_fired = true;
            return BTN_EVENT_LONG_PRESS;
        }
    }

    return BTN_EVENT_NONE;
}
