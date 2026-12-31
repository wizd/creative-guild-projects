#define AQUA_HOST_SIM 1
#include "aquarium_ctrl.h"
#include "aquarium_hal.h"
#include "ds18b20.h"
#include "ph_sensor.h"
#include "web_server.h"

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int s_tests_run = 0;
static int s_tests_failed = 0;

#define ASSERT_TRUE(cond) do { \
    if (!(cond)) { \
        fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond); \
        s_tests_failed++; \
        return; \
    } \
} while (0)

#define ASSERT_NEAR(a, b, eps) do { \
    if (fabs((double)(a) - (double)(b)) > (double)(eps)) { \
        fprintf(stderr, "FAIL %s:%d: %.4f != %.4f (eps %.4f)\n", \
                __FILE__, __LINE__, (double)(a), (double)(b), (double)(eps)); \
        s_tests_failed++; \
        return; \
    } \
} while (0)

#define RUN_TEST(fn) do { \
    s_tests_run++; \
    int before = s_tests_failed; \
    fn(); \
    if (s_tests_failed == before) { \
        printf("[PASS] %s\n", #fn); \
    } \
} while (0)

static void test_ds18b20_crc_and_faults(void)
{
    /* Known Maxim/Dallas AN27 CRC-8 test vector */
    const uint8_t vec[8] = {0x02, 0x1C, 0xB8, 0x01, 0x00, 0x00, 0x00, 0xA2};
    ASSERT_TRUE(ds18b20_crc8(vec, 7) == 0xA2U);

    aqua_hal_init();
    ds18b20_ctx_t ctx;
    ds18b20_init(&ctx);

    /* Normal read: 25.25 C = 404 / 16 */
    aqua_sim_set_ds18b20_raw(404, true, false);
    float t = 0.0f;
    ASSERT_TRUE(ds18b20_read_blocking(&ctx, &t) == AQUA_OK);
    ASSERT_NEAR(t, 25.25f, 0.01f);
    ASSERT_TRUE(ctx.valid);

    /* Power-on reset sentinel 85.0 C (0x0550) must be rejected */
    aqua_sim_set_ds18b20_raw(0x0550, true, false);
    ASSERT_TRUE(ds18b20_read_blocking(&ctx, &t) == AQUA_ERR_HW);

    /* Corrupt CRC rejected and increments crc_errors */
    aqua_sim_set_ds18b20_raw(400, true, true);
    ASSERT_TRUE(ds18b20_read_blocking(&ctx, &t) == AQUA_ERR_CRC);
    ASSERT_TRUE(ctx.crc_errors == 1U);

    /* Disconnected sensor after 3 consecutive errors marks invalid */
    aqua_sim_set_ds18b20_raw(400, false, false);
    ASSERT_TRUE(ds18b20_read_blocking(&ctx, &t) == AQUA_ERR_NO_DEVICE);
    ASSERT_TRUE(!ctx.valid);
}

static void test_ph_nernst_and_calibration(void)
{
    aqua_hal_init();
    ph_sensor_ctx_t ctx;
    ph_sensor_init(&ctx, NULL);

    /* Neutral 1650 mV @ 25C -> pH 6.86 */
    aqua_sim_set_ph_mv(1650U);
    float ph = 0.0f;
    ASSERT_TRUE(ph_sensor_read(&ctx, 25.0f, &ph) == AQUA_OK);
    ASSERT_NEAR(ph, 6.86f, 0.02f);

    /* Acidic buffer 4.01 -> delta = -2.85 pH -> +168.6 mV => ~1819 mV */
    aqua_sim_set_ph_mv(1819U);
    ASSERT_TRUE(ph_sensor_read(&ctx, 25.0f, &ph) == AQUA_OK);
    ASSERT_NEAR(ph, 4.01f, 0.05f);

    /* Nernst temperature compensation: at 35C slope is steeper by 308.15/298.15 */
    float ph_25 = ph_sensor_mv_to_ph(&ctx.cal, 1819.0f, 25.0f);
    float ph_35 = ph_sensor_mv_to_ph(&ctx.cal, 1819.0f, 35.0f);
    ASSERT_TRUE(ph_35 > ph_25);

    /* Two-point calibration */
    ASSERT_TRUE(ph_sensor_calibrate_neutral(&ctx, 6.86f, 1660.0f) == AQUA_OK);
    ASSERT_TRUE(ph_sensor_calibrate_slope(&ctx, 4.01f, 1825.0f, 25.0f) == AQUA_OK);
    ASSERT_NEAR(ctx.cal.slope_mv_per_ph_25c, (1825.0f - 1660.0f) / (4.01f - 6.86f), 0.1f);

    /* Shorted probe (<100 mV) triggers error and invalidates after 3 samples */
    aqua_sim_set_ph_mv(15U);
    ASSERT_TRUE(ph_sensor_read(&ctx, 25.0f, &ph) == AQUA_ERR_HW);
    ASSERT_TRUE(ph_sensor_read(&ctx, 25.0f, &ph) == AQUA_ERR_HW);
    ASSERT_TRUE(ph_sensor_read(&ctx, 25.0f, &ph) == AQUA_ERR_HW);
    ASSERT_TRUE(!ctx.valid);
}

static void test_thermostat_hysteresis_dwell_and_safety(void)
{
    aqua_hal_init();
    aqua_config_t cfg;
    aqua_config_set_defaults(&cfg);
    aqua_thermostat_state_t st;
    memset(&st, 0, sizeof(st));

    /* Below 24.5 C -> turns ON */
    aqua_thermostat_step(&st, &cfg, 24.4f, true, 1000ULL);
    ASSERT_TRUE(st.heater_on && aqua_hal_get_heater_relay());

    /* At 25.6 C BEFORE min_on_s (30s) -> stays ON (anti-short-cycling) */
    aqua_thermostat_step(&st, &cfg, 25.6f, true, 15000ULL);
    ASSERT_TRUE(st.heater_on);

    /* After 31s at 25.6 C -> turns OFF */
    aqua_thermostat_step(&st, &cfg, 25.6f, true, 32000ULL);
    ASSERT_TRUE(!st.heater_on && !aqua_hal_get_heater_relay());

    /* Hard critical over-temp (32.5 C) cuts OFF even under FORCE_ON override */
    cfg.heater_override = AQUA_OVERRIDE_FORCE_ON;
    aqua_thermostat_step(&st, &cfg, 26.0f, true, 40000ULL);
    ASSERT_TRUE(st.heater_on);
    aqua_thermostat_step(&st, &cfg, 32.5f, true, 41000ULL);
    ASSERT_TRUE(!st.heater_on && st.safety_cutoff && !aqua_hal_get_heater_relay());

    /* Sensor fault always cuts heater OFF */
    aqua_thermostat_step(&st, &cfg, 24.0f, false, 45000ULL);
    ASSERT_TRUE(!st.heater_on && st.safety_cutoff);
}

static void test_pump_fault_detection(void)
{
    aqua_hal_init();
    aqua_config_t cfg;
    aqua_config_set_defaults(&cfg);
    aqua_pump_state_t st;
    memset(&st, 0, sizeof(st));

    /* Nominal startup & grace period (3s) ignores transient current */
    aqua_pump_step(&st, &cfg, 20.0f, 1000ULL);
    ASSERT_TRUE(st.pump_on && st.fault == AQUA_PUMP_OK);

    /* After startup grace, <80 mA for 3 ticks -> DRY_RUN */
    aqua_pump_step(&st, &cfg, 15.0f, 5000ULL);
    aqua_pump_step(&st, &cfg, 15.0f, 6000ULL);
    aqua_pump_step(&st, &cfg, 15.0f, 7000ULL);
    ASSERT_TRUE(st.fault == AQUA_PUMP_FAULT_DRY_RUN);

    /* Recovers when normal 600 mA restored */
    aqua_pump_step(&st, &cfg, 600.0f, 8000ULL);
    ASSERT_TRUE(st.fault == AQUA_PUMP_OK);

    /* Stall overcurrent (>2500 mA) for 3 ticks -> latches OVERCURRENT & cuts relay */
    aqua_pump_step(&st, &cfg, 2900.0f, 9000ULL);
    aqua_pump_step(&st, &cfg, 2900.0f, 10000ULL);
    aqua_pump_step(&st, &cfg, 2900.0f, 11000ULL);
    ASSERT_TRUE(st.fault == AQUA_PUMP_FAULT_OVERCURRENT);
    ASSERT_TRUE(!st.pump_on && !aqua_hal_get_pump_relay());
}

static void test_light_schedule_ramp_and_midnight_wrap(void)
{
    aqua_hal_init();
    aqua_config_t cfg;
    aqua_config_set_defaults(&cfg);
    aqua_light_state_t st;
    memset(&st, 0, sizeof(st));

    /* 07:30 -> OFF */
    aqua_light_step(&st, &cfg, 7U * 60U + 30U);
    ASSERT_TRUE(st.brightness_pct == 0U && strcmp(st.phase, "off") == 0);

    /* 08:15 -> sunrise (~50% of 85%) */
    aqua_light_step(&st, &cfg, 8U * 60U + 15U);
    ASSERT_TRUE(strcmp(st.phase, "sunrise") == 0 && st.brightness_pct > 30U && st.brightness_pct < 60U);

    /* 12:00 -> day (85%) */
    aqua_light_step(&st, &cfg, 12U * 60U);
    ASSERT_TRUE(strcmp(st.phase, "day") == 0 && st.brightness_pct == 85U && aqua_hal_get_led_pwm() > 2500U);

    /* 19:45 -> sunset */
    aqua_light_step(&st, &cfg, 19U * 60U + 45U);
    ASSERT_TRUE(strcmp(st.phase, "sunset") == 0 && st.brightness_pct > 25U && st.brightness_pct < 60U);

    /* Midnight wrap test: 22:00 -> 02:00, check 00:30 is day */
    cfg.light_on_min = 22U * 60U;
    cfg.light_off_min = 2U * 60U;
    aqua_light_step(&st, &cfg, 30U);
    ASSERT_TRUE(strcmp(st.phase, "day") == 0 && st.brightness_pct == 85U);
}

static void test_feeder_schedule_and_servo_sweep(void)
{
    aqua_hal_init();
    aqua_config_t cfg;
    aqua_config_set_defaults(&cfg);
    aqua_feeder_state_t st;
    memset(&st, 0, sizeof(st));
    st.last_triggered_minute_key = -1;
    st.feeds_day_key = -1;

    /* Slot 0 is 08:30 (510 min), 1 portion */
    aqua_feeder_step(&st, &cfg, 100, 510U, true, 1000ULL, 1735600000ULL);
    ASSERT_TRUE(st.phase == AQUA_FEED_MOVING_DUMP);
    ASSERT_TRUE(st.feeds_today == 1U);
    ASSERT_TRUE(aqua_hal_get_servo_pulse_us() == cfg.servo_dump_us);

    /* Complete full sweep */
    aqua_feeder_step(&st, &cfg, 100, 510U, true, 1500ULL, 1735600001ULL);
    ASSERT_TRUE(st.phase == AQUA_FEED_HOLDING_DUMP);
    aqua_feeder_step(&st, &cfg, 100, 510U, true, 2300ULL, 1735600002ULL);
    ASSERT_TRUE(st.phase == AQUA_FEED_RETURNING);
    ASSERT_TRUE(aqua_hal_get_servo_pulse_us() == cfg.servo_rest_us);
    aqua_feeder_step(&st, &cfg, 100, 510U, true, 3000ULL, 1735600003ULL);
    ASSERT_TRUE(st.phase == AQUA_FEED_IDLE && aqua_hal_get_servo_pulse_us() == 0U);

    /* Same minute must NOT double-trigger */
    aqua_feeder_step(&st, &cfg, 100, 510U, true, 4000ULL, 1735600004ULL);
    ASSERT_TRUE(st.phase == AQUA_FEED_IDLE && st.feeds_today == 1U);
}

static void test_alarm_manager_and_api_router(void)
{
    aqua_hal_init();
    aqua_engine_t eng;
    aqua_engine_init(&eng);

    aqua_sim_set_ds18b20_raw((int16_t)(30.0f * 16.0f), true, false); /* 30.0 C -> TEMP_HIGH */
    aqua_sim_set_ph_mv(1650U);
    aqua_sim_set_pump_isense_mv(600U);

    /* Run several engine ticks to complete DS18B20 conversion & alarm debounce */
    uint64_t t_ms = 1000ULL;
    uint64_t ep = 1735600000ULL;
    for (int i = 0; i < 6; ++i) {
        aqua_engine_step(&eng, t_ms, ep, 100, 600U, true);
        t_ms += 1000ULL;
        ep += 1ULL;
    }

    ASSERT_TRUE((eng.alarms.active_mask & AQUA_ALARM_TEMP_HIGH) != 0U);
    ASSERT_TRUE(aqua_sim_get_status_led(AQUA_LED_ALARM));
    ASSERT_TRUE(aqua_sim_get_buzzer());

    /* Verify REST API router endpoints */
    aqua_api_ctx_t api_ctx = { .engine = &eng, .on_wifi_save = NULL, .on_config_saved = NULL };
    char buf[49152];

    aqua_http_resp_t r = aqua_api_handle(&api_ctx, "GET", "/", NULL, t_ms, ep, 10, buf, sizeof(buf));
    ASSERT_TRUE(r.status_code == 200 && strstr(buf, "创客公会 #31") != NULL);

    r = aqua_api_handle(&api_ctx, "GET", "/api/status", NULL, t_ms, ep, 10, buf, sizeof(buf));
    ASSERT_TRUE(r.status_code == 200 && strstr(buf, "\"temp_c\":30.00") != NULL);

    r = aqua_api_handle(&api_ctx, "POST", "/api/alarms/ack", NULL, t_ms, ep, 10, buf, sizeof(buf));
    ASSERT_TRUE(r.status_code == 200 && !aqua_sim_get_buzzer());

    r = aqua_api_handle(&api_ctx, "POST", "/api/config",
                        "{\"temp_target_c\":26.5,\"light_max_pct\":70}", t_ms, ep, 10, buf, sizeof(buf));
    ASSERT_TRUE(r.status_code == 200);
    ASSERT_NEAR(eng.cfg.temp_target_c, 26.5f, 0.01f);
    ASSERT_TRUE(eng.cfg.light_max_pct == 70U);

    r = aqua_api_handle(&api_ctx, "POST", "/api/feed", "{\"portions\":2}", t_ms, ep, 10, buf, sizeof(buf));
    ASSERT_TRUE(r.status_code == 200 && eng.feeder.feeds_today == 1U);

    r = aqua_api_handle(&api_ctx, "POST", "/api/wifi",
                        "{\"ssid\":\"MakerGuild-Lab\",\"password\":\"testpass123\"}", t_ms, ep, 10, buf, sizeof(buf));
    ASSERT_TRUE(r.status_code == 200 && strcmp(eng.net.ssid, "MakerGuild-Lab") == 0);
}

int main(void)
{
    RUN_TEST(test_ds18b20_crc_and_faults);
    RUN_TEST(test_ph_nernst_and_calibration);
    RUN_TEST(test_thermostat_hysteresis_dwell_and_safety);
    RUN_TEST(test_pump_fault_detection);
    RUN_TEST(test_light_schedule_ramp_and_midnight_wrap);
    RUN_TEST(test_feeder_schedule_and_servo_sweep);
    RUN_TEST(test_alarm_manager_and_api_router);

    printf("\nSummary: %d tests run, %d failed\n", s_tests_run, s_tests_failed);
    return (s_tests_failed == 0) ? 0 : 1;
}
