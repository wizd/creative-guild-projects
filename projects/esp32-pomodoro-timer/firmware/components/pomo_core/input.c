#include "pomo_input.h"

void encoder_init(encoder_t *e, bool a, bool b)
{
    *e = (encoder_t){.ab = a << 1 | b};
}

int encoder_feed(encoder_t *e, bool a, bool b)
{
    // Index: previous AB << 2 | current AB. Impossible double steps count as nothing.
    static const int8_t step[16] = {0, -1, 1, 0, 1, 0, 0, -1, -1, 0, 0, 1, 0, 1, -1, 0};
    uint8_t ab = a << 1 | b;
    e->accum += step[e->ab << 2 | ab];
    e->ab = ab;
    if (ab != 3) // detent rests with both contacts open
        return 0;
    int detent = e->accum >= 2 ? 1 : e->accum <= -2 ? -1 : 0;
    e->accum = 0;
    return detent;
}

void button_init(button_t *b, bool pressed, int64_t now_ms)
{
    *b = (button_t){.raw = pressed, .down = pressed, .changed_ms = now_ms, .down_ms = now_ms,
                    .fired = pressed ? UINT8_MAX : 0};
}

void button_consume(button_t *b)
{
    if (b->down)
        b->fired = UINT8_MAX;
}

button_event_t button_poll(button_t *b, bool pressed, int64_t now_ms)
{
    if (pressed != b->raw) {
        b->raw = pressed;
        b->changed_ms = now_ms;
    }
    if (b->raw != b->down && now_ms - b->changed_ms >= BUTTON_DEBOUNCE_MS) {
        b->down = b->raw;
        if (b->down) {
            b->down_ms = now_ms;
            b->fired = 0;
        } else if (b->fired == 0) {
            return BUTTON_CLICK;
        }
    }
    if (b->down && b->fired != UINT8_MAX) {
        int64_t held = now_ms - b->down_ms;
        if (b->fired == 0 && held >= BUTTON_LONG_MS) {
            b->fired = 1;
            return BUTTON_LONG;
        }
        if (b->fired == 1 && held >= BUTTON_RESET_MS) {
            b->fired = 2;
            return BUTTON_RESET;
        }
    }
    return BUTTON_NONE;
}
