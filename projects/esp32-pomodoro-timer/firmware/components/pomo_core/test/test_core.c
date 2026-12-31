// Host tests: make -C firmware/components/pomo_core/test
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "pomo_input.h"
#include "pomo_leds.h"
#include "pomo_melody.h"
#include "pomo_settings.h"
#include "pomo_timer.h"
#include "pomo_ui.h"

static int checks;
#define CHECK(cond) do { checks++; if (!(cond)) { \
    printf("FAIL %s:%d %s\n", __func__, __LINE__, #cond); exit(1); } } while (0)

#define MIN 60000
static const pomo_plan_t plan = {.minutes = {25, 5, 15}, .rounds = 4};

static void test_full_cycle(void)
{
    pomo_t p;
    pomo_phase_t done;
    int64_t now = 1000;
    pomo_init(&p, &plan, MIN);
    CHECK(p.phase == POMO_WORK && p.run == POMO_READY && p.round == 1 && p.remaining_ms == 25 * MIN);
    for (int cycle = 0; cycle < 2; cycle++) {
        for (int round = 1; round <= 4; round++) {
            CHECK(p.phase == POMO_WORK && p.round == round);
            pomo_press(&p, now);
            CHECK(!pomo_tick(&p, now + 25 * MIN - 1, &done));
            now += 25 * MIN;
            CHECK(pomo_tick(&p, now, &done) && done == POMO_WORK);
            CHECK(!pomo_tick(&p, now, &done)); // reported once
            CHECK(p.phase == (round == 4 ? POMO_LONG : POMO_SHORT) && p.run == POMO_READY);
            CHECK(p.remaining_ms == (round == 4 ? 15u : 5u) * MIN);
            pomo_press(&p, now);
            now += (round == 4 ? 15 : 5) * MIN;
            CHECK(pomo_tick(&p, now, &done) && done != POMO_WORK);
        }
        CHECK(p.phase == POMO_WORK && p.round == 1);
    }
}

static void test_pause_resume(void)
{
    pomo_t p;
    pomo_phase_t done;
    pomo_init(&p, &plan, MIN);
    pomo_press(&p, 0);
    pomo_press(&p, 10 * MIN);
    CHECK(p.run == POMO_PAUSED && pomo_remaining(&p, 99 * MIN) == 15 * MIN);
    CHECK(pomo_permille(&p, 99 * MIN) == 400);
    CHECK(!pomo_tick(&p, 99 * MIN, &done));
    pomo_press(&p, 100 * MIN);
    CHECK(!pomo_tick(&p, 115 * MIN - 1, &done) && pomo_tick(&p, 115 * MIN, &done));
    pomo_press(&p, 0);
    pomo_pause(&p, 1 * MIN);
    pomo_pause(&p, 3 * MIN); // no-op when already paused
    CHECK(p.run == POMO_PAUSED && p.remaining_ms == 4 * MIN);
}

static void test_rotate(void)
{
    pomo_t p;
    pomo_init(&p, &plan, MIN);
    CHECK(pomo_rotate(&p, 5) && p.plan.minutes[POMO_WORK] == 30 && p.remaining_ms == 30 * MIN);
    CHECK(pomo_rotate(&p, -200) && p.remaining_ms == 1 * MIN);
    CHECK(!pomo_rotate(&p, -1)); // already at the stop
    CHECK(pomo_rotate(&p, 1000) && p.remaining_ms == 99 * MIN);
    pomo_press(&p, 0);
    CHECK(!pomo_rotate(&p, 1) && pomo_remaining(&p, 0) == 99 * MIN); // locked while running
    pomo_press(&p, 9 * MIN);
    CHECK(!pomo_rotate(&p, -80) && p.remaining_ms == 10 * MIN && p.total_ms == 19 * MIN);
    CHECK(p.plan.minutes[POMO_WORK] == 99); // a paused tweak is not remembered
    pomo_rotate(&p, -80);
    CHECK(p.remaining_ms == 1 * MIN);
    pomo_rotate(&p, 1000);
    CHECK(p.remaining_ms == 99 * MIN);
}

static void test_switch_and_plan(void)
{
    pomo_t p;
    pomo_phase_t done;
    pomo_init(&p, &plan, MIN);
    pomo_switch(&p);
    CHECK(p.phase == POMO_SHORT);
    pomo_switch(&p);
    CHECK(p.phase == POMO_LONG);
    pomo_switch(&p);
    CHECK(p.phase == POMO_WORK && p.round == 1);
    pomo_press(&p, 0);
    pomo_switch(&p); // skip while running follows the natural order
    CHECK(p.phase == POMO_SHORT && p.run == POMO_READY);
    pomo_press(&p, 0);
    pomo_switch(&p);
    CHECK(p.phase == POMO_WORK && p.round == 2);

    pomo_plan_t other = {.minutes = {50, 10, 30}, .rounds = 1, .auto_start = true};
    pomo_press(&p, 0);
    pomo_set_plan(&p, &other);
    CHECK(p.run == POMO_RUNNING && pomo_remaining(&p, 0) == 25 * MIN && p.round == 1); // running phase untouched
    CHECK(pomo_tick(&p, 25 * MIN, &done));
    CHECK(p.phase == POMO_LONG && p.run == POMO_RUNNING && pomo_remaining(&p, 25 * MIN) == 30 * MIN);
}

static int turn(encoder_t *e, const char *sequence)
{
    int total = 0;
    for (; *sequence; sequence++)
        total += encoder_feed(e, (*sequence - '0') >> 1, (*sequence - '0') & 1);
    return total;
}

static void test_encoder(void)
{
    encoder_t e;
    encoder_init(&e, 1, 1);
    CHECK(turn(&e, "1023") == 1);
    CHECK(turn(&e, "2013") == -1);
    CHECK(turn(&e, "102310231023") == 3);
    CHECK(turn(&e, "1313131023") == 1);  // contact bounce at the start
    CHECK(turn(&e, "10101010223") == 1); // and in the middle
    CHECK(turn(&e, "13") == 0);          // half a click and back
    CHECK(turn(&e, "1013") == 0);
}

static void test_button(void)
{
    button_t b;
    button_init(&b, false, 0);
    CHECK(button_poll(&b, true, 100) == BUTTON_NONE);
    CHECK(button_poll(&b, false, 105) == BUTTON_NONE); // bounce
    CHECK(button_poll(&b, true, 110) == BUTTON_NONE);
    CHECK(button_poll(&b, true, 130) == BUTTON_NONE);
    CHECK(button_poll(&b, false, 200) == BUTTON_NONE);
    CHECK(button_poll(&b, false, 220) == BUTTON_CLICK);
    CHECK(button_poll(&b, false, 240) == BUTTON_NONE);
    int longs = 0, resets = 0, clicks = 0;
    for (int64_t t = 1000; t < 12000; t += 10) {
        button_event_t ev = button_poll(&b, t < 11000, t);
        longs += ev == BUTTON_LONG;
        resets += ev == BUTTON_RESET;
        clicks += ev == BUTTON_CLICK;
    }
    CHECK(longs == 1 && resets == 1 && clicks == 0);
    button_poll(&b, true, 20000);
    button_poll(&b, true, 20020);
    button_consume(&b);
    CHECK(button_poll(&b, true, 25000) == BUTTON_NONE);
    button_poll(&b, false, 25010);
    CHECK(button_poll(&b, false, 25040) == BUTTON_NONE);
    button_init(&b, true, 0); // woken by this very press
    button_poll(&b, false, 500);
    CHECK(button_poll(&b, false, 530) == BUTTON_NONE);
    button_poll(&b, true, 600);
    button_poll(&b, true, 630);
    button_poll(&b, false, 700);
    CHECK(button_poll(&b, false, 730) == BUTTON_CLICK);
}

static void test_leds(void)
{
    rgb_t c = progress_color(0);
    CHECK(c.r == 0 && c.g == 255 && c.b == 0);
    c = progress_color(500);
    CHECK(c.r == 255 && c.g == 255 && c.b == 0);
    c = progress_color(1000);
    CHECK(c.r == 255 && c.g == 0 && c.b == 0);
    for (int p = 1; p <= 1000; p++) { // the gradient never jumps
        rgb_t a = progress_color(p - 1), b = progress_color(p);
        CHECK(abs(a.r - b.r) <= 1 && abs(a.g - b.g) <= 1);
    }
    rgb_t ring[RING_LEDS];
    ring_render(ring, POMO_RUNNING, 500, 100, 0);
    CHECK(ring[0].r == 255 && ring[1].r == 255 && ring[2].r < 30 && ring[3].r < 30 && ring[3].r > 0);
    ring_render(ring, POMO_RUNNING, 1000, 40, 0);
    CHECK(ring[3].r == 102 && ring[3].g == 0);
    ring_render(ring, POMO_RUNNING, 1000, 0, 0);
    CHECK(ring[0].r == 0);
    ring_render(ring, POMO_PAUSED, 1000, 100, 0);
    int dim = ring[0].r;
    ring_render(ring, POMO_PAUSED, 1000, 100, 1200);
    CHECK(dim < 40 && ring[0].r == 255);
}

static void test_melody(void)
{
    melody_t m = {0};
    CHECK(!melody_playing(&m) && !melody_tick(&m, 0));
    for (int id = 0; id < MELODY_COUNT; id++) {
        melody_start(&m, id, 0);
        CHECK(m.hz > 0);
        int64_t t = 0;
        while (melody_playing(&m) && t < 10000)
            melody_tick(&m, t += 10);
        CHECK(!melody_playing(&m) && m.hz == 0 && t < 5000);
    }
    melody_start(&m, MELODY_WORK_DONE, 0);
    melody_tick(&m, 100000); // a stalled caller must not loop or overrun
    CHECK(!melody_playing(&m) && m.hz == 0);
}

static void test_settings(void)
{
    settings_t s, before;
    const char *err = NULL;
    settings_defaults(&s);
    CHECK(settings_valid(&s) && s.plan.minutes[POMO_WORK] == 25 && s.plan.rounds == 4);
    CHECK(settings_parse_form(&s, "work=50&short=10&long=20&rounds=3&auto_start=1&brightness=0&volume=100", &err));
    CHECK(s.plan.minutes[0] == 50 && s.plan.minutes[1] == 10 && s.plan.minutes[2] == 20 && s.plan.rounds == 3);
    CHECK(s.plan.auto_start && s.brightness == 0 && s.volume == 100);
    CHECK(settings_parse_form(&s, "ssid=My+Home%20%26%E7%95%AA%E8%8C%84&password=p%40ss%2Bword", &err));
    CHECK(!strcmp(s.ssid, "My Home &\xE7\x95\xAA\xE8\x8C\x84") && !strcmp(s.password, "p@ss+word"));

    static const char *const bad[][2] = {
        {"work=0", "work"}, {"work=100", "work"}, {"work=", "work"}, {"work=5x", "work"}, {"work=-3", "work"},
        {"work=99999999999999999999", "work"}, {"rounds=9", "rounds"}, {"brightness=101", "brightness"},
        {"password=short", "password"}, {"tz=", "tz"}, {"ntp=", "ntp"}, {"ssid=%zz", "ssid"}, {"ssid=%4", "ssid"},
        {"ssid=a%00b", "ssid"}, {"ssid=123456789012345678901234567890123", "ssid"}, {"work=30&short=0", "short"},
    };
    before = s;
    for (size_t i = 0; i < sizeof bad / sizeof *bad; i++) {
        CHECK(!settings_parse_form(&s, bad[i][0], &err) && !strcmp(err, bad[i][1]));
        CHECK(!memcmp(&s, &before, sizeof s)); // all or nothing
    }
    CHECK(settings_parse_form(&s, "", &err) && settings_parse_form(&s, "&&unknown=1&=&work", &err) == false);
    CHECK(settings_parse_form(&s, "password=&volume=5", &err) && !strcmp(s.password, "p@ss+word"));
    CHECK(settings_parse_form(&s, "ssid=Other&password=", &err) && !s.password[0]);
    CHECK(settings_parse_form(&s, "ssid=Other&password=12345678&forget_wifi=1", &err) && !s.ssid[0] && !s.password[0]);

    char json[512];
    settings_parse_form(&s, "ssid=a%22b%5Cc&password=topsecret", &err);
    CHECK(settings_to_json(&s, json, sizeof json) == strlen(json));
    CHECK(strstr(json, "\"ssid\":\"a\\\"b\\\\c\"") && strstr(json, "\"has_password\":true") && !strstr(json, "topsecret"));
    CHECK(settings_to_json(&s, json, 20) == 0);
    s.plan.rounds = 0;
    CHECK(!settings_valid(&s));
    memset(&s, 0xFF, sizeof s);
    CHECK(!settings_valid(&s));
}

static void save_pbm(const uint8_t *fb, const char *name)
{
    const char *dir = getenv("SCREEN_DIR");
    if (!dir)
        return;
    char path[256];
    snprintf(path, sizeof path, "%s/%s.pbm", dir, name);
    FILE *f = fopen(path, "w");
    fprintf(f, "P1\n%d %d\n", UI_WIDTH, UI_HEIGHT);
    for (int y = 0; y < UI_HEIGHT; y++)
        for (int x = 0; x < UI_WIDTH; x++)
            fprintf(f, "%d\n", fb[y / 8 * UI_WIDTH + x] >> y % 8 & 1);
    fclose(f);
}

static int lit(const uint8_t *fb, int x0, int x1, int y)
{
    int n = 0;
    for (int x = x0; x < x1; x++)
        n += fb[y / 8 * UI_WIDTH + x] >> y % 8 & 1;
    return n;
}

static void test_ui(void)
{
    uint8_t fb[UI_BYTES], other[UI_BYTES];
    ui_model_t m = {.phase = POMO_WORK, .run = POMO_READY, .round = 1, .rounds = 4, .remaining_ms = 25 * MIN,
                    .hour = 9, .minute = 41, .battery_pct = 85, .net = UI_NET_ONLINE};
    ui_render(fb, &m);
    save_pbm(fb, "ready");
    CHECK(lit(fb, 2, 126, 50) == 0);
    m.remaining_ms = 25 * MIN - 999; // still shows 25:00
    ui_render(other, &m);
    CHECK(!memcmp(fb, other, UI_BYTES));
    m.remaining_ms -= 1;
    ui_render(other, &m);
    CHECK(memcmp(fb, other, UI_BYTES));

    m = (ui_model_t){.phase = POMO_WORK, .run = POMO_RUNNING, .round = 3, .rounds = 4, .remaining_ms = 754000,
                     .permille = 497, .hour = 14, .minute = 28, .battery_pct = 62, .net = UI_NET_ONLINE};
    ui_render(fb, &m);
    save_pbm(fb, "running");
    CHECK(lit(fb, 2, 126, 50) == 61);
    m = (ui_model_t){.phase = POMO_SHORT, .run = POMO_PAUSED, .round = 2, .rounds = 4, .remaining_ms = 183000,
                     .permille = 390, .hour = -1, .battery_pct = 18, .net = UI_NET_SETUP};
    ui_render(fb, &m);
    save_pbm(fb, "paused");
    m = (ui_model_t){.phase = POMO_LONG, .run = POMO_RUNNING, .round = 8, .rounds = 8, .remaining_ms = 0,
                     .permille = 1000, .hour = 23, .minute = 59, .battery_pct = 100, .net = UI_NET_CONNECTING};
    ui_render(fb, &m);
    save_pbm(fb, "long");
    CHECK(lit(fb, 2, 126, 50) == 124);
    const char *lines[] = {"Join this WiFi:", "Pomodoro-1A2B", "pass 40718263", "then open", "http://192.168.4.1"};
    ui_render_text(fb, "WIFI SETUP", lines, 5);
    save_pbm(fb, "setup");
    const char *wild[] = {"\xFF\x01 a line that is much too long for the screen", "", "", "", "", "ignored"};
    ui_render_text(fb, "", wild, 6); // clipped, no overflow (ASan)
    CHECK(fb[0] == 0);
}

int main(void)
{
    test_full_cycle();
    test_pause_resume();
    test_rotate();
    test_switch_and_plan();
    test_encoder();
    test_button();
    test_leds();
    test_melody();
    test_settings();
    test_ui();
    printf("10 test groups, %d checks passed\n", checks);
}
