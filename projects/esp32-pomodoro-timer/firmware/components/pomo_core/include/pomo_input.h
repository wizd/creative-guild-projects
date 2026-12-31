// EC11 decoding: quadrature with detents, and click / hold classification.
#pragma once
#include <stdbool.h>
#include <stdint.h>

typedef struct {
    uint8_t ab;   // last levels, A in bit 1, B in bit 0
    int8_t accum; // quarter steps since the last detent
} encoder_t;

void encoder_init(encoder_t *e, bool a, bool b);

// Feed both levels after any edge. Returns -1, 0 or +1 detents.
int encoder_feed(encoder_t *e, bool a, bool b);

#define BUTTON_DEBOUNCE_MS 20
#define BUTTON_LONG_MS 700
#define BUTTON_RESET_MS 8000

typedef enum { BUTTON_NONE, BUTTON_CLICK, BUTTON_LONG, BUTTON_RESET } button_event_t;

typedef struct {
    bool raw, down;
    int64_t changed_ms, down_ms;
    uint8_t fired; // events already reported during this hold; UINT8_MAX = swallow it
} button_t;

// A button that is already held (it just woke us up) is ignored until released.
void button_init(button_t *b, bool pressed, int64_t now_ms);
button_event_t button_poll(button_t *b, bool pressed, int64_t now_ms);

// The hold was used for something else (hold + rotate), do not report it.
void button_consume(button_t *b);
