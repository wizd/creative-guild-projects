#define _POSIX_C_SOURCE 200809L
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#include "button_led.h"
#include "cJSON.h"
#include "dns_server.h"
#include "driver/gpio.h"
#include "driver/ledc.h"
#include "esp_adc/adc_oneshot.h"
#include "feed_engine.h"
#include "feed_log.h"
#include "feeder_types.h"
#include "ir_sensor.h"
#include "nvs.h"
#include "nvs_store.h"
#include "scheduler.h"
#include "servo_gate.h"
#include "web_api.h"
#include "wifi_ntp.h"

static int s_tests_run = 0;

#define RUN_TEST(fn) do { \
    printf("  [RUN ] %s ... ", #fn); \
    fn(); \
    s_tests_run++; \
    printf("PASS\n"); \
} while (0)

static void test_servo_math_and_dispense(void)
{
    assert(servo_gate_angle_to_us(0) == 500);
    assert(servo_gate_angle_to_us(90) == 1500);
    assert(servo_gate_angle_to_us(180) == 2500);
    assert(servo_gate_angle_to_us(240) == 2500);
    /* Project #26 open angle = 80 deg => 500 + 80*2000/180 = 1388 us */
    assert(servo_gate_angle_to_us(80) == 1388);

    /* 14-bit LEDC @ 50Hz (20000us): 1500us => round(1500*16383/20000) = 1229 */
    assert(servo_gate_us_to_duty(1500, 14) == 1229);
    assert(servo_gate_us_to_duty(500, 14) == 410);

    /* Hold duration clamping + 5000ms fail-safe max */
    assert(servo_gate_calc_hold_ms(1, 650) == 650);
    assert(servo_gate_calc_hold_ms(3, 650) == 1950);
    assert(servo_gate_calc_hold_ms(10, 1000) == FEEDER_MAX_OPEN_MS);

    mock_ledc_reset();
    feeder_settings_t cfg;
    feeder_settings_default(&cfg);
    assert(servo_gate_init(18, &cfg) == ESP_OK);

    servo_status_t st;
    servo_gate_get_status(&st);
    assert(st.current_deg == 0);
    assert(st.pwm_attached == false); /* Detached after boot settle */
    assert(mock_ledc_last_duty() == 0);

    uint16_t open_ms = 0;
    assert(servo_gate_dispense(2, &open_ms) == ESP_OK);
    assert(open_ms == 1300);
    servo_gate_get_status(&st);
    assert(st.current_deg == 0);      /* Fail-safe returned to closed_deg */
    assert(st.pwm_attached == false); /* Detached after dispense */
    assert(st.total_cycles == 1);
    assert(mock_ledc_update_count() > 10); /* Smooth stepping + anti-jam wiggle */
}

static void test_nvs_persistence_and_sanitization(void)
{
    mock_nvs_reset();
    assert(nvs_store_init() == ESP_OK);

    feeder_settings_t cfg;
    assert(nvs_store_load_settings(&cfg) == ESP_OK);
    assert(cfg.closed_deg == 0);
    assert(cfg.open_deg == 80);
    assert(strcmp(cfg.timezone, "CST-8") == 0);

    /* Deliberately inject out-of-range settings and verify clamping */
    cfg.closed_deg = 5;
    cfg.open_deg = 999;
    cfg.portion_ms = 9999;
    cfg.grams_per_portion = 0;
    cfg.ir_adc_threshold_mv = 1800;
    strncpy(cfg.api_token, "secret-token-26", sizeof(cfg.api_token) - 1);
    assert(nvs_store_save_settings(&cfg) == ESP_OK);

    feeder_settings_t loaded;
    assert(nvs_store_load_settings(&loaded) == ESP_OK);
    assert(loaded.closed_deg == 5);
    assert(loaded.open_deg == 80);
    assert(loaded.portion_ms == 3000);
    assert(loaded.grams_per_portion == 1);
    assert(loaded.ir_adc_threshold_mv == 1800);
    assert(strcmp(loaded.api_token, "secret-token-26") == 0);

    /* WiFi creds save/load/clear */
    wifi_creds_t w = { .configured = true };
    strcpy(w.ssid, "Home24G");
    strcpy(w.password, "pass1234");
    assert(nvs_store_save_wifi(&w) == ESP_OK);

    wifi_creds_t w2;
    assert(nvs_store_load_wifi(&w2) == ESP_OK);
    assert(w2.configured && strcmp(w2.ssid, "Home24G") == 0);

    assert(nvs_store_clear_wifi() == ESP_OK);
    assert(nvs_store_load_wifi(&w2) == ESP_OK);
    assert(!w2.configured);
}

static void test_ir_sensor_debounce_and_hysteresis(void)
{
    feeder_settings_t cfg;
    feeder_settings_default(&cfg);
    cfg.ir_mode = IR_MODE_DIGITAL;
    cfg.ir_low_active_high = true;

    ir_status_t st;
    memset(&st, 0, sizeof(st));

    /* 2 samples HIGH should NOT flip yet (debounce = 3) */
    ir_sensor_eval_sample(&st, &cfg, true, 2100);
    ir_sensor_eval_sample(&st, &cfg, true, 2100);
    assert(!st.low_food);
    /* Single glitch back to LOW resets debounce */
    ir_sensor_eval_sample(&st, &cfg, false, 600);
    assert(!st.low_food && st.debounce_count == 0);
    /* 3 consecutive HIGH flips to low_food = true */
    for (int i = 0; i < 3; i++) ir_sensor_eval_sample(&st, &cfg, true, 2200);
    assert(st.low_food);

    /* Analog mode with threshold 1650mV, hysteresis 200mV => hi=1750, lo=1550 */
    cfg.ir_mode = IR_MODE_ANALOG;
    cfg.ir_adc_threshold_mv = 1650;
    cfg.ir_adc_hysteresis_mv = 200;
    memset(&st, 0, sizeof(st));

    /* 1700mV is inside deadband (<1750): stays OK */
    for (int i = 0; i < 5; i++) ir_sensor_eval_sample(&st, &cfg, false, 1700);
    assert(!st.low_food);

    /* 1800mV >= 1750 for 3 samples => flips LOW */
    for (int i = 0; i < 3; i++) ir_sensor_eval_sample(&st, &cfg, false, 1800);
    assert(st.low_food);

    /* Drops to 1600mV (> lo 1550) => remains LOW (hysteresis prevents chatter!) */
    for (int i = 0; i < 5; i++) ir_sensor_eval_sample(&st, &cfg, false, 1600);
    assert(st.low_food);

    /* Drops to 1400mV <= 1550 for 3 samples => clears LOW */
    for (int i = 0; i < 3; i++) ir_sensor_eval_sample(&st, &cfg, false, 1400);
    assert(!st.low_food);
}

static void test_button_short_and_long_press_fsm(void)
{
    button_fsm_t fsm;
    memset(&fsm, 0, sizeof(fsm));

    /* 20ms bounce spike ignored */
    assert(button_fsm_step(&fsm, true, 20) == BTN_EVENT_NONE);
    assert(button_fsm_step(&fsm, false, 20) == BTN_EVENT_NONE);

    /* Short press: held 200ms then released -> fires SHORT_PRESS on release */
    for (int i = 0; i < 10; i++) {
        assert(button_fsm_step(&fsm, true, 20) == BTN_EVENT_NONE);
    }
    assert(button_fsm_step(&fsm, false, 20) == BTN_EVENT_NONE);
    assert(button_fsm_step(&fsm, false, 20) == BTN_EVENT_NONE);
    assert(button_fsm_step(&fsm, false, 20) == BTN_EVENT_SHORT_PRESS);

    /* Long press: held 5000ms -> fires LONG_PRESS_WIFI_RESET, release does NOT fire short press */
    button_event_t long_evt = BTN_EVENT_NONE;
    for (int i = 0; i < 260; i++) {
        button_event_t e = button_fsm_step(&fsm, true, 20);
        if (e != BTN_EVENT_NONE) long_evt = e;
    }
    assert(long_evt == BTN_EVENT_LONG_PRESS_WIFI_RESET);
    for (int i = 0; i < 5; i++) {
        assert(button_fsm_step(&fsm, false, 20) == BTN_EVENT_NONE);
    }
}

static uint8_t s_cb_sched_id = 0;
static uint8_t s_cb_portions = 0;
static void test_sched_cb(uint8_t id, uint8_t portions)
{
    s_cb_sched_id = id;
    s_cb_portions = portions;
}

static void test_scheduler_crud_matching_and_dedup(void)
{
    mock_nvs_reset();
    s_cb_sched_id = 0;
    s_cb_portions = 0;

    assert(scheduler_init(test_sched_cb) == ESP_OK);
    feed_schedule_t list[FEEDER_MAX_SCHEDULES];
    assert(scheduler_list(list) == 2); /* 2 seeded defaults (08:00 & 18:30) */

    /* Add a Wednesday-only lunch schedule at 12:15 for 3 portions */
    feed_schedule_t lunch = {
        .id = 0, .enabled = true, .hour = 12, .minute = 15,
        .days_mask = FEEDER_DAY_WED, .portions = 3, .label = "周三加餐"
    };
    uint8_t new_id = 0;
    assert(scheduler_upsert(&lunch, &new_id) == ESP_OK);
    assert(new_id == 3);

    /* Unsynced time (year 1970) must NEVER fire */
    struct tm t_old = { .tm_year = 70, .tm_yday = 1, .tm_wday = 3, .tm_hour = 12, .tm_min = 15 };
    assert(scheduler_tick(&t_old) == 0);

    /* Wrong weekday (Tuesday) must NOT fire */
    struct tm t_tue = { .tm_year = 126, .tm_yday = 100, .tm_wday = 2, .tm_hour = 12, .tm_min = 15 };
    assert(scheduler_tick(&t_tue) == 0);

    /* Exact Wednesday 12:15 fires once, second tick in same minute deduplicated! */
    struct tm t_wed = { .tm_year = 126, .tm_yday = 101, .tm_wday = 3, .tm_hour = 12, .tm_min = 15 };
    assert(scheduler_tick(&t_wed) == 3);
    assert(s_cb_sched_id == 3 && s_cb_portions == 3);
    assert(scheduler_tick(&t_wed) == 0); /* Dedup! */

    /* Next schedule from 07:30 Wednesday should be 08:00 (30 min away) */
    struct tm t_morn = { .tm_year = 126, .tm_yday = 101, .tm_wday = 3, .tm_hour = 7, .tm_min = 30 };
    next_schedule_info_t next;
    scheduler_get_next(&t_morn, &next);
    assert(next.has_next && next.hour == 8 && next.minute == 0 && next.minutes_until == 30);

    /* Delete lunch schedule */
    assert(scheduler_delete(3) == ESP_OK);
    assert(scheduler_list(list) == 2);
}

static void test_feed_log_ring_buffer_and_csv(void)
{
    mock_nvs_reset();
    assert(feed_log_init() == ESP_OK);

    int64_t base_ts = 1798700000LL; /* Valid 2026 timestamp */
    /* Insert 105 entries to verify wrap-around at FEEDER_MAX_LOGS=100 */
    for (int i = 0; i < 105; i++) {
        assert(feed_log_append(base_ts + i * 60, FEED_SRC_WEB, 0, 1, 10, 650,
                               (i == 104), (i == 104) ? FEED_RES_LOW_FOOD_WARN : FEED_RES_OK,
                               NULL) == ESP_OK);
    }

    feed_log_entry_t out[FEEDER_MAX_LOGS];
    size_t n = feed_log_list(out, FEEDER_MAX_LOGS);
    assert(n == FEEDER_MAX_LOGS);
    assert(out[0].seq == 105 && out[0].food_low == true); /* Newest first */
    assert(out[99].seq == 6);                             /* Oldest retained */

    char csv[4096];
    size_t csv_len = feed_log_format_csv(csv, sizeof(csv), 5);
    assert(csv_len > 80);
    assert(strstr(csv, "seq,timestamp,iso_time,source") != NULL);
    assert(strstr(csv, "low_food_warn") != NULL);

    assert(feed_log_clear() == ESP_OK);
    assert(feed_log_list(out, 10) == 0);
}

static void test_dns_captive_portal_packet(void)
{
    /* Minimal DNS query for "connectivitycheck.gstatic.com" */
    const uint8_t query[] = {
        0x12, 0x34, 0x01, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
        4, 't', 'e', 's', 't', 3, 'c', 'o', 'm', 0x00,
        0x00, 0x01, 0x00, 0x01
    };
    uint8_t resp[128];
    uint32_t ip_be = 0x0104A8C0U; /* 192.168.4.1 in little-endian memory == network bytes C0 A8 04 01 */
    size_t len = dns_server_build_reply(query, sizeof(query), resp, sizeof(resp), ip_be);
    assert(len == sizeof(query) + 16);
    assert(resp[0] == 0x12 && resp[1] == 0x34); /* TxID preserved */
    assert((resp[2] & 0x80U) != 0);            /* QR=1 response */
    assert(resp[7] == 1);                      /* ANCOUNT=1 */
    assert(memcmp(resp + len - 4, &ip_be, 4) == 0);

    /* Reject truncated query */
    assert(dns_server_build_reply(query, 10, resp, sizeof(resp), ip_be) == 0);
}

static void test_web_api_and_feed_engine_integration(void)
{
    mock_nvs_reset();
    mock_gpio_reset();
    mock_ledc_reset();

    feeder_settings_t cfg;
    feeder_settings_default(&cfg);
    assert(button_led_init(27, 25, 26, 19) == ESP_OK);
    assert(servo_gate_init(18, &cfg) == ESP_OK);
    assert(ir_sensor_init(35, 34, &cfg) == ESP_OK);
    assert(feed_log_init() == ESP_OK);
    assert(feed_engine_init(&cfg) == ESP_OK);

    /* Simulate low food on GPIO35 (active-high) for 3 samples */
    mock_gpio_set_input(35, 1);
    ir_sensor_poll();
    ir_sensor_poll();
    ir_sensor_poll();
    assert(ir_sensor_is_low_food());

    /* Execute integrated dispense through feed_engine */
    feed_log_entry_t entry;
    feed_result_t res = feed_engine_dispense(2, FEED_SRC_APP, 0, &entry);
    assert(res == FEED_RES_LOW_FOOD_WARN);
    assert(entry.portions == 2 && entry.grams_est == 20 && entry.food_low == true);

    /* Verify JSON parsers & serializers */
    uint8_t p = 0;
    feed_source_t src = FEED_SRC_UNKNOWN;
    assert(web_api_parse_feed_req("{\"portions\":3,\"source\":\"app\"}", &p, &src));
    assert(p == 3 && src == FEED_SRC_APP);
    assert(!web_api_parse_feed_req("{\"portions\":99}", &p, &src));

    feeder_settings_t updated;
    assert(web_api_parse_settings_req("{\"open_deg\":85,\"api_token\":\"tok123\"}", &cfg, &updated));
    assert(updated.open_deg == 85 && strcmp(updated.api_token, "tok123") == 0);

    /* Settings JSON MUST NOT leak raw api_token */
    char *sjson = web_api_build_settings_json(&updated);
    assert(sjson != NULL);
    assert(strstr(sjson, "\"api_token_set\":true") != NULL);
    assert(strstr(sjson, "tok123") == NULL);
    free(sjson);

    /* Constant-time token check */
    assert(web_api_check_token("", NULL));
    assert(web_api_check_token("tok123", "tok123"));
    assert(!web_api_check_token("tok123", "tok124"));
    assert(!web_api_check_token("tok123", NULL));

    /* Servo test parser */
    uint16_t ang = 999;
    assert(web_api_parse_servo_test_req("{\"action\":\"half\"}", &cfg, &ang));
    assert(ang == 40);
    assert(web_api_parse_servo_test_req("{\"angle\":75}", &cfg, &ang));
    assert(ang == 75);
}

int main(void)
{
    printf("Running GuildFeeder #26 ESP32 Firmware Host Unit & Integration Tests...\n");
    RUN_TEST(test_servo_math_and_dispense);
    RUN_TEST(test_nvs_persistence_and_sanitization);
    RUN_TEST(test_ir_sensor_debounce_and_hysteresis);
    RUN_TEST(test_button_short_and_long_press_fsm);
    RUN_TEST(test_scheduler_crud_matching_and_dedup);
    RUN_TEST(test_feed_log_ring_buffer_and_csv);
    RUN_TEST(test_dns_captive_portal_packet);
    RUN_TEST(test_web_api_and_feed_engine_integration);
    printf("ALL %d C FIRMWARE TEST SUITES PASSED!\n", s_tests_run);
    return 0;
}
