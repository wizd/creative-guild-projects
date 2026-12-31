// SPDX-License-Identifier: MIT
// Unit tests for the hardware independent firmware logic.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "battery.h"
#include "button_fsm.h"
#include "canvas.h"
#include "pattern.h"
#include "reconnect.h"
#include "screen.h"
#include "volume.h"

static int checks, tests;
#define CHECK(c)                                                                                                       \
    do {                                                                                                               \
        checks++;                                                                                                      \
        if (!(c)) {                                                                                                    \
            fprintf(stderr, "%s:%d: FAILED %s\n", __func__, __LINE__, #c);                                             \
            exit(1);                                                                                                   \
        }                                                                                                              \
    } while (0)

static font_t font;

// Run a button for `ms` at a 10 ms poll rate and count events
typedef struct {
    int n[5];
} counts_t;

static uint32_t hold(button_fsm_t *b, bool level, uint32_t from, uint32_t ms, counts_t *c)
{
    for (uint32_t t = from; t < from + ms; t += 10) {
        c->n[button_fsm_update(b, level, t)]++;
    }
    return from + ms;
}

static void test_button_click(void)
{
    button_fsm_t b;
    counts_t c = {0};
    button_fsm_init(&b, 1000, 0);
    uint32_t t = hold(&b, true, 1000, 200, &c);
    CHECK(c.n[BTN_EVT_PRESS] == 1 && c.n[BTN_EVT_CLICK] == 0);
    hold(&b, false, t, 200, &c);
    CHECK(c.n[BTN_EVT_CLICK] == 1 && c.n[BTN_EVT_LONG] == 0);
}

static void test_button_bounce_is_ignored(void)
{
    button_fsm_t b;
    counts_t c = {0};
    button_fsm_init(&b, 1000, 0);
    uint32_t t = 0;
    for (int i = 0; i < 20; i++) { // 10 ms glitches never last BTN_DEBOUNCE_MS
        t = hold(&b, i & 1, t, 10, &c);
    }
    hold(&b, false, t, 100, &c);
    CHECK(c.n[BTN_EVT_PRESS] == 0 && c.n[BTN_EVT_CLICK] == 0);
}

static void test_button_long_suppresses_click(void)
{
    button_fsm_t b;
    counts_t c = {0};
    button_fsm_init(&b, 1000, 0);
    uint32_t t = hold(&b, true, 0, 3000, &c);
    hold(&b, false, t, 200, &c);
    CHECK(c.n[BTN_EVT_LONG] == 1 && c.n[BTN_EVT_CLICK] == 0);
}

static void test_button_repeat(void)
{
    button_fsm_t b;
    counts_t c = {0};
    button_fsm_init(&b, 400, 120);
    hold(&b, true, 0, 1030, &c); // pressed at 30, repeats from 430 every 120 ms
    CHECK(c.n[BTN_EVT_PRESS] == 1 && c.n[BTN_EVT_REPEAT] == 5 && c.n[BTN_EVT_LONG] == 0);
}

static void test_button_survives_tick_wrap(void)
{
    button_fsm_t b;
    counts_t c = {0};
    button_fsm_init(&b, 1000, 0);
    hold(&b, true, UINT32_MAX - 495, 200, &c);
    CHECK(c.n[BTN_EVT_LONG] == 0);
    for (uint32_t i = 0; i < 150; i++) {
        c.n[button_fsm_update(&b, true, UINT32_MAX - 295 + i * 10)]++;
    }
    CHECK(c.n[BTN_EVT_LONG] == 1);
}

static void test_battery_curve(void)
{
    CHECK(battery_percent(3000) == 0);
    CHECK(battery_percent(3300) == 0);
    CHECK(battery_percent(4200) == 100);
    CHECK(battery_percent(3750) == 45);
    for (uint32_t mv = 3000; mv < 4300; mv++) {
        CHECK(battery_percent(mv) <= battery_percent(mv + 1));
    }
}

static battery_state_t settle(battery_t *b, uint32_t mv, bool vbus, bool chg, uint32_t *t, int n)
{
    battery_state_t s = b->state;
    while (n--) {
        *t += 1000;
        s = battery_update(b, mv, vbus, chg, *t);
    }
    return s;
}

static void test_battery_hysteresis(void)
{
    battery_t b;
    uint32_t t = 0;
    battery_init(&b);
    CHECK(settle(&b, 3700, false, false, &t, 1) == BATT_NORMAL);
    CHECK(settle(&b, 3450, false, false, &t, 60) == BATT_LOW);
    CHECK(settle(&b, 3550, false, false, &t, 60) == BATT_LOW); // inside the hysteresis band
    CHECK(settle(&b, 3650, false, false, &t, 60) == BATT_NORMAL);
}

static void test_battery_sag_does_not_alarm(void)
{
    battery_t b;
    uint32_t t = 0;
    battery_init(&b);
    settle(&b, 3700, false, false, &t, 10);
    CHECK(settle(&b, 3300, false, false, &t, 1) == BATT_NORMAL); // one bass hit
    CHECK(settle(&b, 3700, false, false, &t, 20) == BATT_NORMAL);
}

static void test_battery_critical_and_charging(void)
{
    battery_t b;
    uint32_t t = 0;
    battery_init(&b);
    CHECK(settle(&b, 3200, false, false, &t, 1) == BATT_LOW);
    CHECK(settle(&b, 3200, false, false, &t, 4) == BATT_LOW);
    CHECK(settle(&b, 3200, false, false, &t, 2) == BATT_CRITICAL);
    CHECK(settle(&b, 3450, false, false, &t, 60) == BATT_CRITICAL); // rebound must not restart it
    CHECK(settle(&b, 3450, true, true, &t, 1) == BATT_CHARGING);
    CHECK(settle(&b, 4180, true, false, &t, 1) == BATT_FULL);
    CHECK(settle(&b, 4150, false, false, &t, 1) == BATT_NORMAL);
}

static void test_volume_scale(void)
{
    uint8_t v = 0;
    int steps = 0;
    while (v < VOLUME_MAX) {
        uint8_t n = volume_step(v, 1);
        CHECK(n > v);
        CHECK(volume_step(n, -1) == v); // up and down are symmetric
        v = n;
        steps++;
    }
    CHECK(steps == VOLUME_STEPS);
    CHECK(volume_step(VOLUME_MAX, 1) == VOLUME_MAX && volume_step(0, -1) == 0);
    CHECK(volume_to_gain(0) == 0 && volume_to_gain(127) == GAIN_UNITY);
    for (int i = 0; i < 127; i++) {
        CHECK(volume_to_gain(i) < volume_to_gain(i + 1));
    }
}

static void test_pcm_full_scale_and_mono(void)
{
    gain_ramp_t r = {.current = GAIN_UNITY, .target = GAIN_UNITY};
    const int16_t in[4] = {INT16_MIN, INT16_MAX, 1, -1};
    int32_t out[8];
    pcm_render(&r, in, 2, out, 2);
    CHECK(out[0] == INT32_MIN && out[1] == 32767 * 65536 && out[2] == 65536 && out[3] == -65536);
    pcm_render(&r, in, 1, out, 4);
    CHECK(out[0] == out[1] && out[0] == INT32_MIN && out[6] == out[7] && out[6] == -65536);
}

static void test_pcm_ramp_is_smooth(void)
{
    enum { N = 2048 };
    static int16_t in[N];
    static int32_t out[N * 2];
    for (int i = 0; i < N; i++) {
        in[i] = 1000;
    }
    gain_ramp_t r = {.current = 0, .target = GAIN_UNITY};
    pcm_render(&r, in, 1, out, N);
    CHECK(r.current == GAIN_UNITY);
    for (int i = 1; i < N; i++) {
        CHECK(out[2 * i] - out[2 * i - 2] >= 0 && out[2 * i] - out[2 * i - 2] <= 64 * 1000);
    }
    r.target = 0;
    pcm_render(&r, in, 1, out, N);
    CHECK(r.current == 0 && out[2 * N - 1] == 0);
}

static void test_patterns(void)
{
    pattern_player_t p = {0};
    CHECK(!pattern_level(&p, 0));
    pattern_play(&p, &PATTERN_LOW_BATTERY, 100);
    CHECK(pattern_level(&p, 100) && pattern_level(&p, 599) && !pattern_level(&p, 600) && pattern_level(&p, 1100));
    pattern_set(&p, &PATTERN_LOW_BATTERY, 700); // same pattern keeps its phase
    CHECK(!pattern_level(&p, 700));
    pattern_play(&p, &BEEP_LOW_BATTERY, 0);
    int edges = 0;
    bool last = false;
    for (uint32_t t = 0; t < 2000; t++) {
        bool l = pattern_level(&p, t);
        edges += l && !last;
        last = l;
    }
    CHECK(edges == 2 && !last);
    pattern_play(&p, &PATTERN_ON, 0);
    CHECK(pattern_level(&p, 123456));
}

static void test_reconnect_backoff(void)
{
    reconnect_t r;
    reconnect_start(&r, 0);
    CHECK(!reconnect_due(&r, 499) && reconnect_due(&r, 500));
    CHECK(!reconnect_due(&r, 600)); // one attempt at a time
    int attempts = 1;
    uint32_t t = 5000, last_wait = 0;
    while (true) {
        reconnect_failed(&r, t);
        if (!r.active) {
            break;
        }
        uint32_t wait = r.next_at - t;
        CHECK(wait >= last_wait && wait <= 30000);
        last_wait = wait;
        t = r.next_at;
        CHECK(reconnect_due(&r, t));
        attempts++;
    }
    CHECK(attempts == RECONNECT_MAX_ATTEMPTS);
    reconnect_start(&r, t);
    reconnect_stop(&r);
    reconnect_failed(&r, t);
    CHECK(!reconnect_due(&r, t + 100000));
}

static void test_utf8(void)
{
    const char *s = "aé中😀";
    CHECK(utf8_next(&s) == 'a' && utf8_next(&s) == 0xE9 && utf8_next(&s) == 0x4E2D && utf8_next(&s) == 0x1F600);
    CHECK(utf8_next(&s) == 0);
    const char bad[] = {(char)0xE4, (char)0xB8, 0, 'x', 0}; // title cut in the middle of a character
    s = bad;
    CHECK(utf8_next(&s) == 0xFFFD && utf8_next(&s) == 0 && s == bad + 2);
}

static void test_font_and_canvas(void)
{
    font_t f;
    CHECK(!font_open(&f, (const uint8_t *)"XXXX\1\0\0\0", 8));
    CHECK(!font_open(&f, font.data, 1000)); // truncated blob
    CHECK(text_width(&font, "A中") == 24);
    CHECK(text_width(&font, "😀") == 16); // falls back to a box
    canvas_t c;
    canvas_clear(&c);
    canvas_text(&c, &font, -8, 0, 0, 24, "中中中"); // clipped on both sides
    int lit = 0;
    for (int x = 0; x < CANVAS_W; x++) {
        lit += c.px[0][x] || c.px[1][x];
        CHECK(x < 24 || (!c.px[0][x] && !c.px[1][x]));
    }
    CHECK(lit > 10);
    canvas_text(&c, &font, 0, 4, 0, 128, "x"); // row out of range is ignored
    canvas_rect(&c, 120, 60, 20, 20, true);    // clipped
}

static void test_scroll(void)
{
    CHECK(scroll_offset(100, 128, 99999) == 0);
    CHECK(scroll_offset(228, 128, 1000) == 0);
    CHECK(scroll_offset(228, 128, 1500 + 400) == 10);
    CHECK(scroll_offset(228, 128, 1500 + 4000 + 100) == 100);
    CHECK(scroll_offset(228, 128, 1500 + 4000 + 1500) == 0);
}

static void test_screen_renders_all_states(void)
{
    canvas_t c;
    screen_model_t m = {.device_name = "ESP32 Speaker", .volume = 127, .battery_percent = 100, .speaker_on = true};
    for (int l = LINK_IDLE; l <= LINK_CONNECTED; l++) {
        m.link = l;
        screen_render(&c, &font, &m, 1000);
        CHECK(c.px[6][126] != 0); // the full volume bar reaches the right edge
    }
    memset(m.title, 'W', sizeof(m.title) - 1);
    for (uint32_t t = 0; t < 60000; t += 37) {
        screen_render(&c, &font, &m, t);
    }
}

int main(int argc, char **argv)
{
    static uint8_t blob[1 << 20];
    FILE *f = fopen(argc > 1 ? argv[1] : "font.bin", "rb");
    if (!f) {
        perror("font");
        return 2;
    }
    size_t n = fread(blob, 1, sizeof(blob), f);
    fclose(f);
    CHECK(font_open(&font, blob, n));

#define RUN(t) (t(), tests++, printf("ok  %s\n", #t))
    RUN(test_button_click);
    RUN(test_button_bounce_is_ignored);
    RUN(test_button_long_suppresses_click);
    RUN(test_button_repeat);
    RUN(test_button_survives_tick_wrap);
    RUN(test_battery_curve);
    RUN(test_battery_hysteresis);
    RUN(test_battery_sag_does_not_alarm);
    RUN(test_battery_critical_and_charging);
    RUN(test_volume_scale);
    RUN(test_pcm_full_scale_and_mono);
    RUN(test_pcm_ramp_is_smooth);
    RUN(test_patterns);
    RUN(test_reconnect_backoff);
    RUN(test_utf8);
    RUN(test_font_and_canvas);
    RUN(test_scroll);
    RUN(test_screen_renders_all_states);
    printf("%d tests, %d checks passed\n", tests, checks);
    return 0;
}
