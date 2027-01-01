#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

#include "aquaguard_fsm.h"
#include "aquaguard_power.h"
#include "aquaguard_protocol.h"
#include "aquaguard_sht40.h"

static void test_sht40_crc_and_conversion(void) {
    /* Verify Sensirion datasheet CRC-8 test vector: 0xBEEF -> 0x92 */
    const uint8_t vec[2] = {0xBEU, 0xEFU};
    assert(ag_sht40_crc8(vec, 2) == 0x92U);

    /* Construct a valid frame for ~2.00 C and ~60.0 %RH:
     * raw_t = round((2 + 45) / 175 * 65535) = 17601 = 0x44C1
     * raw_rh = round((60 + 6) / 125 * 65535) = 34602 = 0x872A
     */
    uint8_t frame[6] = {0x44U, 0xC1U, 0x00U, 0x87U, 0x2AU, 0x00U};
    frame[2] = ag_sht40_crc8(&frame[0], 2);
    frame[5] = ag_sht40_crc8(&frame[3], 2);

    ag_sht40_reading_t r = {0};
    assert(ag_sht40_parse_frame(frame, &r));
    assert(r.temp_mc > 1950 && r.temp_mc < 2050);
    assert(r.humidity_mrh > 59900 && r.humidity_mrh < 60100);

    /* Corrupt CRC must be rejected */
    frame[2] ^= 0x01U;
    assert(!ag_sht40_parse_frame(frame, &r));

    /* Hysteresis: trigger < 3.0 C, clear >= 4.5 C */
    assert(ag_sht40_update_freeze_latch(2900, false, 3000, 4500) == true);
    assert(ag_sht40_update_freeze_latch(3800, true, 3000, 4500) == true);
    assert(ag_sht40_update_freeze_latch(4500, true, 3000, 4500) == false);
    assert(ag_sht40_update_freeze_latch(3200, false, 3000, 4500) == false);
    printf("[PASS] test_sht40_crc_and_conversion\n");
}

static void test_power_and_battery_budget(void) {
    /* 2xAAA alkaline curve */
    assert(ag_battery_mv_to_pct(3100U, AG_BAT_2X_AAA_ALKALINE) == 100U);
    assert(ag_battery_mv_to_pct(2550U, AG_BAT_2X_AAA_ALKALINE) == 50U);
    assert(ag_battery_mv_to_pct(2000U, AG_BAT_2X_AAA_ALKALINE) == 0U);
    assert(ag_battery_is_low(2250U, AG_BAT_2X_AAA_ALKALINE) == true);
    assert(ag_battery_is_low(2900U, AG_BAT_2X_AAA_ALKALINE) == false);

    /* 1x14500 Li-ion curve */
    assert(ag_battery_mv_to_pct(4200U, AG_BAT_1X_14500_LION) == 100U);
    assert(ag_battery_mv_to_pct(3700U, AG_BAT_1X_14500_LION) == 50U);
    assert(ag_battery_is_low(3400U, AG_BAT_1X_14500_LION) == true);
    assert(ag_battery_is_low(3950U, AG_BAT_1X_14500_LION) == false);

    /* Standby < 15 uA + daily 4s 80mA heartbeat on 800mAh AAA -> > 1 year */
    ag_power_budget_t budget = {
        .standby_ua = 7.3,
        .heartbeat_ma = 80.0,
        .heartbeat_duration_s = 4.0,
        .battery_mah = 800.0,
        .usable_fraction = 0.80,
    };
    double avg_ua = ag_power_avg_current_ua(&budget, AQUAGUARD_DEFAULT_HEARTBEAT_SEC);
    double days = ag_power_estimated_days(&budget, AQUAGUARD_DEFAULT_HEARTBEAT_SEC);
    assert(avg_ua < 15.0);
    assert(days > 365.0);
    printf("[PASS] test_power_and_battery_budget (avg=%.2f uA, est=%.0f days)\n", avg_ua, days);
}

static void test_fsm_leak_wake_mute_and_wet_lockout(void) {
    ag_fsm_t fsm;
    ag_fsm_init(&fsm, NULL);

    /* 1. Daily heartbeat when dry and warm */
    ag_sensor_sample_t hb = {
        .wake_reason = AG_WAKE_TIMER_HEARTBEAT,
        .floor_probe_wet = false,
        .drip_probe_wet = false,
        .wake_latency_ms = 12,
        .sht40_valid = true,
        .temp_mc = 21500,
        .humidity_mrh = 48000,
        .battery_mv = 2950,
        .rssi_dbm = -55,
        .now_sec = 1000,
    };
    ag_fsm_output_t out = ag_fsm_step(&fsm, &hb);
    assert(out.state == AG_STATE_HEARTBEAT);
    assert(!out.buzzer_on);
    assert(out.wifi_tx_required);
    assert(out.next_sleep_sec == AQUAGUARD_DEFAULT_HEARTBEAT_SEC);
    assert(strcmp(out.event_type, "heartbeat") == 0);

    /* 2. Instant floor water leak (<50ms comparator wake) with accidental splash touch inside wet-lockout window */
    ag_sensor_sample_t leak_splash = hb;
    leak_splash.wake_reason = AG_WAKE_LEAK_IRQ;
    leak_splash.floor_probe_wet = true;
    leak_splash.wake_latency_ms = 18;
    leak_splash.touch_pressed = true;
    leak_splash.touch_hold_ms = 500;
    leak_splash.ms_since_leak_edge = 400; /* < 2000ms wet-lockout: must NOT mute! */
    leak_splash.now_sec = 1050;

    out = ag_fsm_step(&fsm, &leak_splash);
    assert(out.state == AG_STATE_LEAK_ALARM);
    assert(out.leak_source == AG_LEAK_FLOOR);
    assert(out.buzzer_on == true);
    assert(out.wifi_tx_required == true);
    assert(out.next_sleep_sec == 60U);
    assert(strcmp(out.event_type, "leak_alarm") == 0);

    /* 3. Deliberate user short-press mute after lockout window */
    ag_sensor_sample_t leak_mute = leak_splash;
    leak_mute.wake_reason = AG_WAKE_TOUCH_PAD;
    leak_mute.ms_since_leak_edge = 5000;
    leak_mute.touch_hold_ms = 600;
    leak_mute.now_sec = 1055;

    out = ag_fsm_step(&fsm, &leak_mute);
    assert(out.state == AG_STATE_MUTED);
    assert(out.buzzer_on == false);
    assert(out.remote_muted == true);
    assert(out.muted_until_sec == 1055U + AQUAGUARD_DEFAULT_MUTE_SEC);

    /* 4. Mute auto-rearms after 15 minutes if water still present */
    ag_sensor_sample_t leak_rearm = leak_mute;
    leak_rearm.touch_pressed = false;
    leak_rearm.now_sec = 1055U + AQUAGUARD_DEFAULT_MUTE_SEC + 10U;
    out = ag_fsm_step(&fsm, &leak_rearm);
    assert(out.state == AG_STATE_LEAK_ALARM);
    assert(out.buzzer_on == true);

    /* 5. Floor dries -> returns to normal heartbeat and clears mute */
    ag_sensor_sample_t dry = hb;
    dry.now_sec = 3000;
    out = ag_fsm_step(&fsm, &dry);
    assert(out.state == AG_STATE_HEARTBEAT);
    assert(out.leak_source == AG_LEAK_NONE);
    assert(!out.buzzer_on);
    assert(!out.remote_muted);

    /* 6. Long-press (>=3s) triggers self-test */
    ag_sensor_sample_t st = hb;
    st.wake_reason = AG_WAKE_TOUCH_PAD;
    st.touch_pressed = true;
    st.touch_hold_ms = 3200;
    st.now_sec = 3100;
    out = ag_fsm_step(&fsm, &st);
    assert(out.state == AG_STATE_SELF_TEST);
    assert(out.buzzer_on == true);
    assert(out.wifi_tx_required == true);
    assert(strcmp(out.event_type, "self_test") == 0);

    printf("[PASS] test_fsm_leak_wake_mute_and_wet_lockout\n");
}

static void test_fsm_freeze_and_drip(void) {
    ag_fsm_t fsm;
    ag_fsm_init(&fsm, NULL);

    ag_sensor_sample_t cold = {
        .wake_reason = AG_WAKE_TIMER_HEARTBEAT,
        .sht40_valid = true,
        .temp_mc = 1800, /* 1.8 C < 3.0 C */
        .humidity_mrh = 72000,
        .battery_mv = 2850,
        .rssi_dbm = -62,
        .now_sec = 5000,
    };
    ag_fsm_output_t out = ag_fsm_step(&fsm, &cold);
    assert(out.state == AG_STATE_FREEZE_WARNING);
    assert(out.freeze_active == true);
    assert(out.buzzer_on == true);
    assert(out.next_sleep_sec == 900U);
    assert(strcmp(out.event_type, "freeze_warning") == 0);

    /* Remote mute from server sync silences buzzer on next cycle */
    ag_fsm_apply_server_sync(&fsm, 5000, true, 3000);
    cold.now_sec = 5100;
    out = ag_fsm_step(&fsm, &cold);
    assert(out.state == AG_STATE_MUTED);
    assert(out.buzzer_on == false);

    /* Simultaneous top drip + floor leak reported as "both" */
    cold.floor_probe_wet = true;
    cold.drip_probe_wet = true;
    cold.now_sec = 6500;
    out = ag_fsm_step(&fsm, &cold);
    assert(out.leak_source == AG_LEAK_BOTH);
    assert(out.state == AG_STATE_LEAK_ALARM);
    printf("[PASS] test_fsm_freeze_and_drip\n");
}

static void test_protocol_encode_hmac_and_reply(void) {
    /* RFC 4231 Test Case 2 for HMAC-SHA256:
     * Key = "Jefe", Data = "what do ya want for nothing?"
     * Expected = 5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843
     */
    char hex[65];
    ag_hmac_sha256_hex(
        (const uint8_t *)"Jefe", 4,
        (const uint8_t *)"what do ya want for nothing?", 28,
        hex
    );
    assert(strcmp(hex, "5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843") == 0);

    ag_fsm_t fsm;
    ag_fsm_init(&fsm, NULL);
    ag_sensor_sample_t s = {
        .wake_reason = AG_WAKE_LEAK_IRQ,
        .floor_probe_wet = true,
        .wake_latency_ms = 14,
        .sht40_valid = true,
        .temp_mc = 19250,
        .humidity_mrh = 65400,
        .battery_mv = 2900,
        .rssi_dbm = -51,
        .now_sec = 100,
    };
    ag_fsm_output_t out = ag_fsm_step(&fsm, &s);
    char json[512];
    int n = ag_protocol_encode_telemetry(json, sizeof(json), "node-kitchen-01", "1.0.0-revB", &s, &out, 7);
    assert(n > 0);
    assert(strstr(json, "\"device_id\":\"node-kitchen-01\"") != NULL);
    assert(strstr(json, "\"event_type\":\"leak_alarm\"") != NULL);
    assert(strstr(json, "\"leak_detected\":true") != NULL);
    assert(strstr(json, "\"leak_source\":\"floor\"") != NULL);
    assert(strstr(json, "\"temp_c\":19.25") != NULL);

    ag_server_reply_t reply = {0};
    assert(ag_protocol_parse_reply("{\"ok\":true,\"mute_active\":true,\"freeze_threshold_c\":2.5}", &reply));
    assert(reply.ok == true);
    assert(reply.mute_active == true);
    assert(reply.freeze_threshold_mc == 2500);
    printf("[PASS] test_protocol_encode_hmac_and_reply\n");
}

int main(void) {
    test_sht40_crc_and_conversion();
    test_power_and_battery_budget();
    test_fsm_leak_wake_mute_and_wet_lockout();
    test_fsm_freeze_and_drip();
    test_protocol_encode_hmac_and_reply();
    printf("ALL AQUAGUARD FIRMWARE CORE UNIT TESTS PASSED (5/5 suites).\n");
    return 0;
}
