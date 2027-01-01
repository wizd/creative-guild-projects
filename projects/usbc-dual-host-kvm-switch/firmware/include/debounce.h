#ifndef KVM_DEBOUNCE_H
#define KVM_DEBOUNCE_H

#include <stdbool.h>
#include <stdint.h>

typedef enum {
    BTN_EVENT_NONE = 0,
    BTN_EVENT_SHORT_PRESS,
    BTN_EVENT_LONG_PRESS
} btn_event_t;

typedef struct {
    bool stable_pressed;
    bool last_raw;
    bool long_fired;
    uint32_t last_change_ms;
    uint32_t pressed_since_ms;
    uint16_t debounce_ms;
    uint16_t long_press_ms;
} btn_debounce_t;

void btn_debounce_init(btn_debounce_t *btn, uint16_t debounce_ms, uint16_t long_press_ms);
btn_event_t btn_debounce_update(btn_debounce_t *btn, bool raw_pressed, uint32_t now_ms);

#endif /* KVM_DEBOUNCE_H */
