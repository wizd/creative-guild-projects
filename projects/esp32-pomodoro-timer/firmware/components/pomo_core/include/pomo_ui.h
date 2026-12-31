// Renders the 128x64 screen into SSD1306 page format. Runs unchanged on the PC for tests.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "pomo_timer.h"

#define UI_WIDTH 128
#define UI_HEIGHT 64
#define UI_BYTES (UI_WIDTH * UI_HEIGHT / 8)

typedef enum { UI_NET_OFF, UI_NET_SETUP, UI_NET_CONNECTING, UI_NET_ONLINE } ui_net_t;

typedef struct {
    pomo_phase_t phase;
    pomo_run_t run;
    uint8_t round, rounds;
    uint32_t remaining_ms;
    uint16_t permille;
    int8_t hour, minute;  // hour < 0: clock not set yet
    int8_t battery_pct;   // < 0: no reading
    ui_net_t net;
} ui_model_t;

void ui_render(uint8_t fb[UI_BYTES], const ui_model_t *m);

// Title bar plus up to five lines of text (21 characters each).
void ui_render_text(uint8_t fb[UI_BYTES], const char *title, const char *const lines[], int count);
