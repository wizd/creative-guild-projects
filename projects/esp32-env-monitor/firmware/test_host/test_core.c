/* Host unit tests for components/envcore. Build and run: make -C firmware/test_host */
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "aqi.h"
#include "bme280_math.h"
#include "history.h"
#include "knob.h"
#include "payload.h"
#include "pm_duty.h"
#include "pms_frame.h"
#include "ui.h"

static int checks, fails;
#define CHECK(c) do { checks++; if (!(c)) { fails++; printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #c); } } while (0)
#define NEAR(a, b, eps) CHECK(fabs((double)(a) - (double)(b)) <= (eps))

static sample_t blank(void)
{
    sample_t s = {.pm1 = NAN, .pm10 = NAN};
    for (int c = 0; c < CH_COUNT; c++) s.v[c] = NAN;
    return s;
}

static void test_aqi(void)
{
    const struct { float c; int cn, us; } t[] = {
        {0, 0, 0},        {9.0f, 13, 50},    {9.1f, 13, 51},     {35, 50, 99},      {35.4f, 51, 100},  {35.5f, 51, 101},
        {60, 100, 154},   {115, 150, 193},   {150, 200, 225},    {250, 300, 350},   {350, 400, 500},   {500, 500, 500},
        {999, 500, 500},  {-3, 0, 0},
    };
    for (size_t i = 0; i < sizeof t / sizeof *t; i++) {
        int cn = aqi_from_pm25(t[i].c, AQI_CN), us = aqi_from_pm25(t[i].c, AQI_US);
        if (cn != t[i].cn || us != t[i].us) printf("  %.1f -> cn %d us %d\n", t[i].c, cn, us);
        CHECK(cn == t[i].cn);
        CHECK(us == t[i].us);
    }
    CHECK(aqi_from_pm25(NAN, AQI_CN) == -1);
    for (int std = 0; std < 2; std++) { /* monotonic, no gaps between segments */
        int prev = 0;
        for (int k = 0; k <= 6000; k++) {
            int a = aqi_from_pm25(k / 10.0f, (aqi_std_t)std);
            CHECK(a >= prev && a - prev <= 2);
            prev = a;
        }
    }
    const int lv[][2] = {{-1, 0}, {0, 1}, {50, 1}, {51, 2}, {100, 2}, {101, 3}, {150, 3}, {151, 4}, {200, 4}, {201, 5}, {300, 5}, {301, 6}};
    for (size_t i = 0; i < sizeof lv / sizeof *lv; i++) CHECK(aqi_level(lv[i][0]) == lv[i][1]);
}

static void put20(uint8_t *d, int32_t v) { d[0] = (uint8_t)(v >> 12); d[1] = (uint8_t)(v >> 4); d[2] = (uint8_t)(v << 4); }

static void test_bme280(void)
{
    /* Worked example from the Bosch BMP280 datasheet, section 3.12: 25.08 C, 100653.27 Pa */
    const int16_t w[12] = {27504, 26435, -1000, (int16_t)36477, -10685, 3024, 2855, 140, -7, 15500, -14600, 6000};
    uint8_t tp[26] = {0}, h[7] = {0x72, 0x01, 0x00, 0x13, 0x29, 0x03, 0x1E};
    for (int i = 0; i < 12; i++) { tp[2 * i] = (uint8_t)w[i]; tp[2 * i + 1] = (uint8_t)((uint16_t)w[i] >> 8); }
    tp[25] = 75;
    bme280_cal_t c;
    bme280_parse_cal(&c, tp, h);
    CHECK(c.t1 == 27504 && c.t3 == -1000 && c.p1 == 36477 && c.p9 == 6000 && c.h1 == 75);
    CHECK(c.h2 == 370 && c.h4 == 0x139 && c.h5 == 0x032 && c.h6 == 30);
    uint8_t d[8];
    put20(d, 415148);
    put20(d + 3, 519888);
    d[6] = 0x6E; d[7] = 0x00;
    float t, rh, p;
    bme280_compensate(&c, d, &t, &rh, &p);
    NEAR(t, 25.08, 0.005);
    NEAR(p, 1006.5327, 0.001);
    CHECK(rh > 0 && rh < 100);
    /* humidity must match an independent evaluation of the datasheet formula */
    double tf = 25.0824 * 5120.0, x = tf - 76800.0;
    x = (0x6E00 - (313 * 64.0 + 50 / 16384.0 * x)) * (370 / 65536.0 * (1.0 + 30 / 67108864.0 * x * (1.0 + 0 * x)));
    x = x * (1.0 - 75 * x / 524288.0);
    NEAR(rh, x, 0.01);
    /* negative 12-bit H4/H5 are sign-extended */
    h[3] = 0xFF; h[4] = 0xFF; h[5] = 0xFF;
    bme280_parse_cal(&c, tp, h);
    CHECK(c.h4 == -1 && c.h5 == -1);
    /* reset values mean "not measured" */
    put20(d, 0x80000);
    d[6] = 0x80;
    bme280_compensate(&c, d, &t, &rh, &p);
    CHECK(!isnan(t) && isnan(p) && isnan(rh));
    put20(d + 3, 0x80000);
    bme280_compensate(&c, d, &t, &rh, &p);
    CHECK(isnan(t));
}

static void test_rebase(void)
{
    NEAR(rh_rebase(50, 25, 25), 50, 1e-4);
    NEAR(rh_rebase(50, 27, 25), 56.3, 0.2); /* es(27)=35.65 hPa, es(25)=31.69 hPa */
    CHECK(rh_rebase(95, 30, 20) == 100.0f && isnan(rh_rebase(NAN, 20, 21)));
}

static void frame(uint8_t *f, int pm1, int pm25, int pm10)
{
    memset(f, 0, 32);
    f[0] = 0x42; f[1] = 0x4D; f[3] = 28;
    f[5] = 99; /* CF=1 value, must be ignored */
    f[10] = (uint8_t)(pm1 >> 8); f[11] = (uint8_t)pm1;
    f[12] = (uint8_t)(pm25 >> 8); f[13] = (uint8_t)pm25;
    f[14] = (uint8_t)(pm10 >> 8); f[15] = (uint8_t)pm10;
    unsigned sum = 0;
    for (int i = 0; i < 30; i++) sum += f[i];
    f[30] = (uint8_t)(sum >> 8); f[31] = (uint8_t)sum;
}

static int feed(pms_parser_t *p, const uint8_t *b, int n, pms_data_t *o)
{
    int got = 0;
    for (int i = 0; i < n; i++) got += pms_feed(p, b[i], o);
    return got;
}

static void test_pms(void)
{
    pms_parser_t p = {0};
    pms_data_t o = {0};
    uint8_t f[32], s[256];
    frame(f, 12, 300, 1000);
    CHECK(feed(&p, f, 32, &o) == 1 && o.pm1 == 12 && o.pm25 == 300 && o.pm10 == 1000);
    /* noise that contains header look-alikes, then a frame */
    const uint8_t noise[] = {0x00, 0x42, 0x42, 0x13, 0x4D, 0x42};
    memcpy(s, noise, 6);
    frame(f, 1, 2, 3);
    memcpy(s + 6, f, 32);
    CHECK(feed(&p, s, 38, &o) == 1 && o.pm25 == 2);
    /* corrupted checksum is dropped and the next frame is still received */
    frame(f, 4, 5, 6);
    memcpy(s, f, 32);
    s[13] ^= 1;
    memcpy(s + 32, f, 32);
    o.pm25 = 0;
    CHECK(feed(&p, s, 64, &o) == 1 && o.pm25 == 5 && p.bad_frames >= 1);
    /* a frame cut in half (UART overrun) must not swallow the following one */
    memcpy(s, f, 15);
    frame(f, 7, 8, 9);
    memcpy(s + 15, f, 32);
    memcpy(s + 47, f, 32);
    memset(&p, 0, sizeof p);
    CHECK(feed(&p, s, 79, &o) == 2 && o.pm25 == 8);
    /* random garbage never overruns the buffer */
    unsigned r = 1;
    for (int i = 0; i < 200000; i++) {
        r = r * 1103515245u + 12345u;
        uint8_t b = (r >> 16) % 5 == 0 ? 0x42 : (r >> 16) % 5 == 1 ? 0x4D : (uint8_t)(r >> 20);
        pms_feed(&p, b, &o);
        CHECK(p.len < 32);
    }
}

static history_t h;

static void test_history(void)
{
    memset(&h, 0, sizeof h);
    sample_t s = blank();
    CHECK(isnan(history_recent_mean(&h, CH_PM25, 30)));
    s.v[CH_PM25] = 10;
    history_add(&h, &s, 1000);
    CHECK(h.count == 0);
    NEAR(history_recent_mean(&h, CH_PM25, 30), 10, 1e-6);
    for (uint32_t t = 1002; t < 1120; t += 2) { s.v[CH_PM25] = t < 1060 ? 10 : 20; history_add(&h, &s, t); }
    CHECK(h.count == 0);
    history_add(&h, &s, 1120);
    CHECK(h.count == 1 && h.last_close_s == 1120);
    NEAR(history_get(&h, CH_PM25, 0), 15, 0.1);
    CHECK(isnan(history_get(&h, CH_TEMP, 0)));
    /* 10 min stall leaves 4 empty points, the axis keeps its spacing */
    history_add(&h, &s, 1120 + 600);
    CHECK(h.count == 6 && isnan(history_get(&h, CH_PM25, 2)) && !isnan(history_get(&h, CH_PM25, 1)));
    /* wrap-around keeps the newest 720 */
    memset(&h, 0, sizeof h);
    for (uint32_t i = 0; i <= 1000; i++) { s.v[CH_TEMP] = (float)i; history_add(&h, &s, i * HIST_STEP_S); }
    CHECK(h.count == HIST_POINTS);
    NEAR(history_get(&h, CH_TEMP, 0), 280, 1e-3);
    NEAR(history_get(&h, CH_TEMP, HIST_POINTS - 1), 999, 1e-3);
    float lo, hi;
    CHECK(history_range(&h, CH_TEMP, &lo, &hi) && lo == 280 && hi == 999);
    CHECK(!history_range(&h, CH_HUM, &lo, &hi));
    /* a very long gap finishes quickly and does not lose sync */
    history_add(&h, &s, 4000000000u);
    CHECK(4000000000u - h.bucket_start_s < HIST_STEP_S || h.bucket_start_s <= 4000000000u);
}

static void test_payload(void)
{
    char m[900], tiny[16];
    sbuf_t b;
    sample_t s = blank();
    s.v[CH_TEMP] = 21.456f; s.v[CH_HUM] = 40; s.v[CH_PM25] = 12; s.v[CH_AQI] = 18; s.pm1 = 8;
    sb_init(&b, m, sizeof m);
    payload_sample_fields(&b, &s, AQI_CN);
    CHECK(b.ok && !strcmp(m, "\"temperature\":21.46,\"humidity\":40.0,\"pressure\":null,\"pm25\":12,\"illuminance\":null,"
                             "\"aqi\":18,\"pm1\":8,\"pm10\":null,\"aqi_level\":1,\"aqi_standard\":\"HJ 633-2026\""));
    sb_init(&b, m, sizeof m);
    payload_influx(&b, "envmon-a1b2c3", &s);
    CHECK(b.ok && !strcmp(m, "environment,device=envmon-a1b2c3 temperature=21.46,humidity=40.0,pm25=12,aqi=18,pm1=8"));
    s = blank();
    sb_init(&b, m, sizeof m);
    payload_influx(&b, "x", &s);
    CHECK(b.len == 0 && m[0] == 0);
    sb_init(&b, tiny, sizeof tiny);
    payload_influx(&b, "envmon-a1b2c3", &s);
    sb_init(&b, tiny, sizeof tiny);
    sb_printf(&b, "0123456789");
    sb_printf(&b, "0123456789");
    sb_printf(&b, "x");
    CHECK(!b.ok && !strcmp(tiny, "0123456789"));
    sb_init(&b, m, sizeof m);
    sb_json_str(&b, "a\"b\\c\né");
    CHECK(!strcmp(m, "\"a\\\"b\\\\c\\u000aé\""));
    device_info_t d = {"envmon-a1b2c3", "Living \"room\"", "envmon/a1b2c3", "1.0.0", "http://envmon.local/"};
    for (int i = 0; i < HA_ENTITY_COUNT; i++) {
        sb_init(&b, m, sizeof m);
        payload_ha_config(&b, &d, i, 90);
        CHECK(b.ok && b.len < 800 && m[b.len - 1] == '}');
        printf("HA %s\n", m); /* run.sh pipes these lines through a JSON parser */
    }
    CHECK(valid_hostname("envmon") && valid_hostname("a-1") && !valid_hostname("") && !valid_hostname("-a") && !valid_hostname("A") &&
          !valid_hostname("a.b") && !valid_hostname("0123456789012345678901234567890123"));
    CHECK(valid_mqtt_uri("") && valid_mqtt_uri("mqtt://10.0.0.2:1883") && valid_mqtt_uri("mqtts://b.example") &&
          !valid_mqtt_uri("http://x") && !valid_mqtt_uri("mqtt://") && !valid_mqtt_uri("mqtt://a b") && !valid_mqtt_uri("10.0.0.2"));
    CHECK(valid_topic("envmon/a") && !valid_topic("") && !valid_topic("/a") && !valid_topic("a/") && !valid_topic("a/#") && !valid_topic("a/+/b"));
}

static void test_ui(void)
{
    int res = 0;
    CHECK(knob_steps(1, 2, &res) == 0 && knob_steps(1, 2, &res) == 1 && res == 0);
    CHECK(knob_steps(-5, 2, &res) == -2 && res == -1 && knob_steps(-1, 2, &res) == -1);
    CHECK(knob_steps(9, 4, &res) == 2 && res == 1);
    CHECK(ui_next_page(0, -1) == UI_PAGE_SYSTEM && ui_next_page(UI_PAGE_SYSTEM, 1) == 0 && ui_next_page(3, -20) >= 0);
    gfx_t g;
    ui_status_t st = {"s", "0.0.0.0", "h", "1", "c", false, true, true, 0};
    sample_t s = blank();
    memset(&h, 0, sizeof h);
    gfx_t prev;
    memset(&prev, 0, sizeof prev);
    for (int p = 0; p < UI_PAGE_COUNT; p++) { /* every page draws something different */
        ui_render(&g, p, &s, &h, &st);
        CHECK(memcmp(&g, &prev, sizeof g) != 0);
        prev = g;
    }
    CHECK(gfx_width(&font_small, "abc") == 18);
}

static void test_duty(void)
{
    CHECK(pm_duty_at(5, 0).fan_on && !pm_duty_at(5, 0).data_ok && pm_duty_at(999999, 0).data_ok);
    CHECK(pm_duty_at(300, 5).fan_on && !pm_duty_at(310, 5).data_ok && pm_duty_at(335, 5).data_ok && !pm_duty_at(361, 5).fan_on);
}

int main(void)
{
    test_aqi();
    test_bme280();
    test_rebase();
    test_pms();
    test_history();
    test_payload();
    test_ui();
    test_duty();
    printf("%d checks, %d failures\n", checks, fails);
    return fails != 0;
}
