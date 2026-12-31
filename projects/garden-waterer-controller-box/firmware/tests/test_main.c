#include "api_router.h"
#include "board_pins.h"
#include "cJSON.h"
#include "config_store.h"
#include "esp_mocks.h"
#include "history_log.h"
#include "irrigation_engine.h"
#include "ntp_sync.h"
#include "power_mgr.h"
#include "soil_sensor.h"
#include "valve_ctrl.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static int s_tests_run = 0;
static int s_tests_failed = 0;

#define ASSERT_TRUE(cond, msg) do { \
    if (!(cond)) { \
        fprintf(stderr, "FAIL [%s:%d]: %s\n", __func__, __LINE__, msg); \
        s_tests_failed++; \
        return; \
    } \
} while (0)

#define ASSERT_EQ(a, b, msg) do { \
    long long _a = (long long)(a), _b = (long long)(b); \
    if (_a != _b) { \
        fprintf(stderr, "FAIL [%s:%d]: %s (got %lld, expected %lld)\n", \
                __func__, __LINE__, msg, _a, _b); \
        s_tests_failed++; \
        return; \
    } \
} while (0)

#define RUN_TEST(fn) do { \
    mock_reset_all(); \
    s_tests_run++; \
    int before = s_tests_failed; \
    fn(); \
    if (s_tests_failed == before) printf("PASS %s\n", #fn); \
} while (0)

/* Helper: construct epoch for UTC+8 (CST-8) local date/time */
static int64_t make_cst8_epoch(int year, int mon, int day, int hour, int min, int sec) {
    ntp_sync_apply_timezone("CST-8");
    struct tm t;
    memset(&t, 0, sizeof(t));
    t.tm_year = year - 1900;
    t.tm_mon = mon - 1;
    t.tm_mday = day;
    t.tm_hour = hour;
    t.tm_min = min;
    t.tm_sec = sec;
    t.tm_isdst = 0;
    return (int64_t)mktime(&t);
}

static void test_config_store_defaults_and_persistence(void) {
    garden_config_t cfg;
    config_store_set_defaults(&cfg);
    ASSERT_EQ(cfg.magic, GROW02_CONFIG_MAGIC, "magic matches");
    ASSERT_EQ(cfg.mode, GARDEN_MODE_AUTO, "default mode AUTO");
    ASSERT_TRUE(cfg.zones[0].enabled && cfg.zones[1].enabled, "Z1-Z2 enabled by default");
    ASSERT_TRUE(!cfg.zones[2].enabled && !cfg.zones[3].enabled, "Z3-Z4 disabled by default");

    /* Out-of-range values should be clamped */
    cfg.zones[0].moisture_low_pct = 80;
    cfg.zones[0].moisture_high_pct = 50; /* invalid: high <= low */
    cfg.power.wake_interval_sec = 5;     /* invalid: < 60 */
    ASSERT_TRUE(config_store_validate_and_clamp(&cfg), "validator flags modification");
    ASSERT_EQ(cfg.zones[0].moisture_high_pct, 90, "high clamped above low");
    ASSERT_EQ(cfg.power.wake_interval_sec, 60, "wake interval clamped to 60s");

    /* NVS round-trip */
    cfg.zones[2].enabled = true;
    snprintf(cfg.zones[2].name, sizeof(cfg.zones[2].name), "Balcony Herbs");
    ASSERT_TRUE(config_store_save(&cfg), "save to NVS");

    garden_config_t loaded;
    ASSERT_TRUE(config_store_load(&loaded), "load from NVS");
    ASSERT_TRUE(loaded.zones[2].enabled, "Z3 persisted enabled");
    ASSERT_TRUE(strcmp(loaded.zones[2].name, "Balcony Herbs") == 0, "Z3 name persisted");
}

static void test_soil_sensor_filter_calibration_and_faults(void) {
    uint16_t noisy[10] = { 100, 1900, 1910, 1895, 1905, 1900, 1902, 1898, 1904, 3300 };
    uint16_t med = soil_sensor_trimmed_mean(noisy, 10);
    ASSERT_TRUE(med >= 1898 && med <= 1905, "trimmed mean rejects impulse spikes");

    bool fault = false;
    ASSERT_EQ(soil_sensor_mv_to_pct(2650, 2650, 1150, &fault), 0, "dry=0%");
    ASSERT_TRUE(!fault, "dry not fault");
    ASSERT_EQ(soil_sensor_mv_to_pct(1150, 2650, 1150, &fault), 100, "wet=100%");
    ASSERT_EQ(soil_sensor_mv_to_pct(1900, 2650, 1150, &fault), 50, "mid=50%");

    soil_sensor_mv_to_pct(120, 2650, 1150, &fault);
    ASSERT_TRUE(fault, "short circuit <200mV detected as fault");
    soil_sensor_mv_to_pct(3250, 2650, 1150, &fault);
    ASSERT_TRUE(fault, "open circuit >3200mV detected as fault");

    garden_config_t cfg;
    config_store_set_defaults(&cfg);
    soil_reading_t readings[GROW02_MAX_ZONES];
    uint16_t vbat_mv = 0;
    uint8_t vbat_pct = 0;
    bool rain = true;
    ASSERT_TRUE(soil_sensor_read_all(&cfg, readings, &vbat_mv, &vbat_pct, &rain), "read_all ok");
    ASSERT_EQ(mock_gpio_get_level(GROW02_PIN_SENSOR_PWR_EN), 0, "sensor power turned OFF after sampling");
    ASSERT_TRUE(vbat_mv >= 12700 && vbat_mv <= 12900, "VBAT divider math accurate (~12.8V)");
    ASSERT_TRUE(!rain, "rain idle dry");
}

static void test_valve_polarity_and_estop(void) {
    ASSERT_TRUE(valve_ctrl_init(true), "active high init");
    ASSERT_EQ(mock_gpio_get_level(GROW02_PIN_VALVE_1), 0, "Z1 off=LOW");
    valve_ctrl_set(0, true);
    ASSERT_EQ(mock_gpio_get_level(GROW02_PIN_VALVE_1), 1, "Z1 on=HIGH");

    /* Switch to opto-isolated active-LOW relay module polarity */
    valve_ctrl_set_polarity(false);
    ASSERT_EQ(mock_gpio_get_level(GROW02_PIN_VALVE_1), 0, "Z1 on=LOW in active-low mode");
    ASSERT_EQ(mock_gpio_get_level(GROW02_PIN_VALVE_2), 1, "Z2 off=HIGH in active-low mode");

    valve_ctrl_emergency_stop_all();
    ASSERT_EQ(valve_ctrl_open_count(), 0, "all closed after estop");
    ASSERT_EQ(mock_gpio_get_level(GROW02_PIN_VALVE_1), 1, "Z1 off=HIGH after estop");
}

static void test_moisture_hysteresis_and_cooldown(void) {
    irrigation_ctx_t ctx;
    irrigation_init(&ctx);
    ctx.cfg.zones[0].strategy = ZONE_STRAT_MOISTURE_ONLY;
    ctx.cfg.zones[0].moisture_low_pct = 30;
    ctx.cfg.zones[0].moisture_high_pct = 60;
    ctx.cfg.zones[0].cooldown_sec = 600;
    ctx.cfg.zones[1].enabled = false;

    int64_t t0 = make_cst8_epoch(2026, 12, 31, 10, 0, 0);
    soil_reading_t r[4] = { {2300, 23, false}, {1700, 63, false}, {1700, 63, false}, {1700, 63, false} };
    irrigation_apply_sensor_readings(&ctx, r, 12800, 73, false);

    /* Moisture 23% < 30% -> should open valve */
    irrigation_tick(&ctx, t0, 10);
    ASSERT_TRUE(ctx.zones[0].valve_open, "Z1 opens when dry");
    ASSERT_EQ(ctx.zones[0].active_trigger, TRIG_MOISTURE, "trigger is MOISTURE");

    /* Moisture rises to 45% (between 30 and 60) -> hysteresis keeps valve open */
    r[0].moisture_pct = 45;
    irrigation_apply_sensor_readings(&ctx, r, 12800, 73, false);
    irrigation_tick(&ctx, t0 + 30, 40);
    ASSERT_TRUE(ctx.zones[0].valve_open, "hysteresis keeps Z1 open at 45%");

    /* Moisture reaches 62% >= 60% -> stops early and records STOPPED_MOISTURE */
    r[0].moisture_pct = 62;
    irrigation_apply_sensor_readings(&ctx, r, 12800, 73, false);
    irrigation_tick(&ctx, t0 + 60, 70);
    ASSERT_TRUE(!ctx.zones[0].valve_open, "Z1 closes at 62%");

    history_entry_t h[4];
    size_t n = history_log_get_recent(&ctx.history, h, 4);
    ASSERT_EQ(n, 1, "1 history entry recorded");
    ASSERT_EQ(h[0].result, HIST_STOPPED_MOISTURE, "result is STOPPED_MOISTURE");
    ASSERT_EQ(h[0].duration_sec, 60, "duration is 60s");

    /* Drops dry again 100s later -> blocked by 600s cooldown */
    r[0].moisture_pct = 20;
    irrigation_apply_sensor_readings(&ctx, r, 12800, 73, false);
    irrigation_tick(&ctx, t0 + 160, 170);
    ASSERT_TRUE(!ctx.zones[0].valve_open, "cooldown prevents immediate re-trigger");

    /* After cooldown expires (>600s since close) -> opens again */
    irrigation_tick(&ctx, t0 + 700, 710);
    ASSERT_TRUE(ctx.zones[0].valve_open, "re-triggers after cooldown");
}

static void test_hybrid_schedule_skip_and_sequential_queue(void) {
    irrigation_ctx_t ctx;
    irrigation_init(&ctx);
    ctx.cfg.power.max_concurrent_valves = 1;

    /* Enable Z1, Z2, Z3 all scheduled at 07:00 */
    for (int i = 0; i < 3; i++) {
        ctx.cfg.zones[i].enabled = true;
        ctx.cfg.zones[i].strategy = ZONE_STRAT_HYBRID;
        ctx.cfg.zones[i].moisture_low_pct = 40;
        ctx.cfg.zones[i].moisture_high_pct = 75;
        ctx.cfg.zones[i].emergency_low_pct = 15;
        ctx.cfg.zones[i].schedules[0].enabled = true;
        ctx.cfg.zones[i].schedules[0].days_mask = 0x7F;
        ctx.cfg.zones[i].schedules[0].hour = 7;
        ctx.cfg.zones[i].schedules[0].minute = 0;
        ctx.cfg.zones[i].schedules[0].duration_sec = 60;
    }

    /* Z1 dry (25%), Z2 wet (65% -> should smart-skip!), Z3 dry (28% -> should queue!) */
    soil_reading_t r[4] = {
        {2275, 25, false}, {1675, 65, false}, {2230, 28, false}, {1700, 63, false}
    };
    irrigation_apply_sensor_readings(&ctx, r, 12800, 73, false);

    int64_t t0700 = make_cst8_epoch(2026, 12, 31, 7, 0, 5);
    irrigation_tick(&ctx, t0700, 100);

    ASSERT_TRUE(ctx.zones[0].valve_open, "Z1 opens immediately");
    ASSERT_TRUE(!ctx.zones[1].valve_open && !ctx.zones[1].queued, "Z2 smart-skipped because soil wet");
    ASSERT_TRUE(!ctx.zones[2].valve_open && ctx.zones[2].queued, "Z3 queued because max_concurrent=1");

    /* Verify Z2 skip was logged */
    history_entry_t h[4];
    ASSERT_EQ(history_log_get_recent(&ctx.history, h, 4), 1, "Z2 skip logged");
    ASSERT_EQ(h[0].zone_id, 2, "logged for Z2");
    ASSERT_EQ(h[0].result, HIST_SKIPPED_WET, "result is SKIPPED_WET");

    /* Advance 60s -> Z1 finishes, Z3 automatically promoted to OPEN */
    irrigation_tick(&ctx, t0700 + 60, 160);
    ASSERT_TRUE(!ctx.zones[0].valve_open, "Z1 finished");
    ASSERT_TRUE(ctx.zones[2].valve_open && !ctx.zones[2].queued, "Z3 promoted from queue");
}

static void test_rain_and_low_battery_interlocks(void) {
    irrigation_ctx_t ctx;
    irrigation_init(&ctx);
    ctx.cfg.zones[0].enabled = true;
    ctx.cfg.zones[0].strategy = ZONE_STRAT_MOISTURE_ONLY;
    ctx.cfg.zones[0].moisture_low_pct = 40;
    ctx.cfg.zones[0].rain_skip = true;
    ctx.cfg.zones[1].enabled = false;

    soil_reading_t r[4] = { {2300, 20, false}, {1700, 60, false}, {1700, 60, false}, {1700, 60, false} };
    int64_t t0 = make_cst8_epoch(2026, 12, 31, 14, 0, 0);

    /* Rain active -> blocks automatic watering */
    irrigation_apply_sensor_readings(&ctx, r, 12800, 73, true);
    irrigation_tick(&ctx, t0, 10);
    ASSERT_TRUE(!ctx.zones[0].valve_open, "rain blocks auto watering");

    /* Rain clears -> opens */
    irrigation_apply_sensor_readings(&ctx, r, 12800, 73, false);
    irrigation_tick(&ctx, t0 + 5, 15);
    ASSERT_TRUE(ctx.zones[0].valve_open, "opens once dry");

    /* Battery drops below 11.2V -> immediate emergency abort */
    irrigation_apply_sensor_readings(&ctx, r, 10800, 0, false);
    irrigation_tick(&ctx, t0 + 15, 25);
    ASSERT_TRUE(!ctx.zones[0].valve_open, "low battery aborts running valve");
    ASSERT_EQ(valve_ctrl_open_count(), 0, "hardware GPIO closed");

    history_entry_t h[4];
    ASSERT_EQ(history_log_get_recent(&ctx.history, h, 4), 1, "abort logged");
    ASSERT_EQ(h[0].result, HIST_ABORTED_LOWBAT, "result is ABORTED_LOWBAT");
}

static void test_history_ring_wraparound(void) {
    history_ring_t ring;
    history_log_init(&ring);
    for (int i = 0; i < 80; i++) {
        history_entry_t e;
        memset(&e, 0, sizeof(e));
        e.timestamp = 1798675200ll + i * 60;
        e.zone_id = (uint8_t)((i % 4) + 1);
        e.duration_sec = (uint16_t)(10 + i);
        ASSERT_TRUE(history_log_append(&ring, &e), "append succeeds");
    }
    ASSERT_EQ(ring.count, GROW02_MAX_HISTORY, "count capped at 64");

    history_entry_t out[GROW02_MAX_HISTORY];
    size_t n = history_log_get_recent(&ring, out, GROW02_MAX_HISTORY);
    ASSERT_EQ(n, GROW02_MAX_HISTORY, "returns 64 items");
    ASSERT_EQ(out[0].duration_sec, 10 + 79, "newest entry first");
    ASSERT_EQ(out[63].duration_sec, 10 + 16, "oldest surviving entry last");
}

static void test_solar_deep_sleep_scheduler(void) {
    irrigation_ctx_t ctx;
    irrigation_init(&ctx);
    ctx.cfg.power.deep_sleep_enabled = true;
    ctx.cfg.power.wake_interval_sec = 1800; /* 30 min */

    /* Zone 1 scheduled at 07:00 daily; current time is 06:50:00 (600s away) */
    int64_t t0650 = make_cst8_epoch(2026, 12, 31, 6, 50, 0);
    uint32_t sleep_s = power_mgr_compute_sleep_sec(&ctx, t0650);
    ASSERT_EQ(sleep_s, 590, "wakes 10s before 07:00 schedule instead of oversleeping 1800s");

    /* Stay-awake window blocks deep sleep */
    power_mgr_extend_stay_awake(&ctx, 600, 10);
    ASSERT_TRUE(!power_mgr_should_enter_deep_sleep(&ctx, 100), "stay awake window blocks sleep");
    ASSERT_TRUE(power_mgr_should_enter_deep_sleep(&ctx, 620), "enters sleep after window expires");

    /* Active valve blocks deep sleep */
    irrigation_manual_valve(&ctx, 0, true, 120, t0650, 620);
    ASSERT_TRUE(!power_mgr_should_enter_deep_sleep(&ctx, 625), "active valve blocks sleep");

    /* Low battery enters 3600s survival sleep */
    irrigation_stop_all(&ctx, HIST_STOPPED_MANUAL, t0650 + 10);
    ctx.telemetry.vbat_mv = 10900;
    ASSERT_EQ(power_mgr_compute_sleep_sec(&ctx, t0650 + 10), 3600, "low-bat survival sleep = 3600s");
}

static void test_api_router_end_to_end(void) {
    irrigation_ctx_t ctx;
    irrigation_init(&ctx);
    ctx.telemetry.epoch = make_cst8_epoch(2026, 12, 31, 12, 0, 0);
    ctx.telemetry.time_synced = true;

    /* GET /api/status */
    api_response_t r = api_router_dispatch(&ctx, "GET", "/api/status", NULL, NULL);
    ASSERT_EQ(r.status_code, 200, "status 200");
    cJSON *j = cJSON_Parse(r.json_body);
    ASSERT_TRUE(j != NULL && cJSON_IsTrue(cJSON_GetObjectItemCaseSensitive(j, "ok")), "valid status json");
    ASSERT_EQ(cJSON_GetArraySize(cJSON_GetObjectItemCaseSensitive(j, "zones")), 4, "4 zones returned");
    cJSON_Delete(j);
    free(r.json_body);

    /* Switch mode to MANUAL */
    r = api_router_dispatch(&ctx, "POST", "/api/mode", "{\"mode\":\"manual\"}", NULL);
    ASSERT_EQ(r.status_code, 200, "mode 200");
    ASSERT_EQ(ctx.cfg.mode, GARDEN_MODE_MANUAL, "mode updated to MANUAL");
    free(r.json_body);

    /* Manual open Zone 1 -> then close -> verify history */
    r = api_router_dispatch(&ctx, "POST", "/api/zones/1/valve", "{\"open\":true,\"duration_sec\":90}", NULL);
    ASSERT_EQ(r.status_code, 200, "open valve 200");
    ASSERT_TRUE(ctx.zones[0].valve_open, "Z1 open");
    free(r.json_body);

    ctx.telemetry.uptime_sec += 15;
    r = api_router_dispatch(&ctx, "POST", "/api/zones/1/valve", "{\"open\":false}", NULL);
    ASSERT_EQ(r.status_code, 200, "close valve 200");
    ASSERT_TRUE(!ctx.zones[0].valve_open, "Z1 closed");
    free(r.json_body);

    /* Enable Zone 3 via PUT /api/zones/3 */
    r = api_router_dispatch(&ctx, "PUT", "/api/zones/3",
        "{\"enabled\":true,\"name\":\"Zone 3 Herbs\",\"strategy\":\"moisture\",\"moisture_low_pct\":28,\"moisture_high_pct\":62}",
        NULL);
    ASSERT_EQ(r.status_code, 200, "PUT zone 3 ok");
    ASSERT_TRUE(ctx.cfg.zones[2].enabled, "Z3 enabled");
    ASSERT_EQ(ctx.cfg.zones[2].strategy, ZONE_STRAT_MOISTURE_ONLY, "Z3 strategy updated");
    free(r.json_body);

    /* WiFi POST stores credentials; GET must NOT leak plaintext password */
    r = api_router_dispatch(&ctx, "POST", "/api/wifi",
        "{\"ssid\":\"GardenWiFi\",\"password\":\"test-pass-1234\",\"tz\":\"UTC0\"}", NULL);
    ASSERT_EQ(r.status_code, 200, "POST wifi ok");
    free(r.json_body);

    r = api_router_dispatch(&ctx, "GET", "/api/wifi", NULL, NULL);
    ASSERT_EQ(r.status_code, 200, "GET wifi ok");
    ASSERT_TRUE(strstr(r.json_body, "test-pass-1234") == NULL, "WiFi password NOT leaked in GET response");
    ASSERT_TRUE(strstr(r.json_body, "\"has_password\":true") != NULL, "has_password flag present");
    free(r.json_body);

    /* Invalid JSON returns 400; unknown route returns 404 */
    r = api_router_dispatch(&ctx, "POST", "/api/mode", "{broken", NULL);
    ASSERT_EQ(r.status_code, 400, "broken JSON -> 400");
    free(r.json_body);

    r = api_router_dispatch(&ctx, "GET", "/api/does-not-exist", NULL, NULL);
    ASSERT_EQ(r.status_code, 404, "unknown path -> 404");
    free(r.json_body);
}

int main(void) {
    RUN_TEST(test_config_store_defaults_and_persistence);
    RUN_TEST(test_soil_sensor_filter_calibration_and_faults);
    RUN_TEST(test_valve_polarity_and_estop);
    RUN_TEST(test_moisture_hysteresis_and_cooldown);
    RUN_TEST(test_hybrid_schedule_skip_and_sequential_queue);
    RUN_TEST(test_rain_and_low_battery_interlocks);
    RUN_TEST(test_history_ring_wraparound);
    RUN_TEST(test_solar_deep_sleep_scheduler);
    RUN_TEST(test_api_router_end_to_end);

    printf("\nSummary: %d tests run, %d failed\n", s_tests_run, s_tests_failed);
    return (s_tests_failed == 0) ? 0 : 1;
}
