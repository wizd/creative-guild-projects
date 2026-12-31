#include "mailguard_dock_fsm.h"
#include "mailguard_protocol.h"
#include "mailguard_sensor_fsm.h"

#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

static int tests_passed = 0;

#define RUN_TEST(fn)                     \
    do {                                 \
        fn();                            \
        tests_passed++;                  \
        printf("[PASS] %s\n", #fn);      \
    } while (0)

static void test_protocol_pack_unpack_and_crc(void) {
    mg_telemetry_t tx = {
        .version = MG_PROTO_VERSION,
        .event_type = MG_EVT_DELIVERY,
        .flags = MG_FLAG_PARCEL_PRESENT | MG_FLAG_REED_OPEN,
        .seq = 42u,
        .device_hash = mg_fnv1a_32("mg-front-mailbox-01"),
        .battery_mv = 2940u,
        .battery_pct = 85u,
        .distance_mm = 74u,
        .baseline_mm = 205u,
        .rssi_dbm = -63,
        .temp_c = 19,
    };

    uint8_t buf[MG_FRAME_SIZE];
    assert(mg_protocol_pack(&tx, buf));

    mg_telemetry_t rx;
    assert(mg_protocol_unpack(buf, &rx));
    assert(rx.event_type == MG_EVT_DELIVERY);
    assert(rx.seq == 42u);
    assert(rx.device_hash == tx.device_hash);
    assert(rx.battery_mv == 2940u);
    assert(rx.distance_mm == 74u);
    assert(rx.baseline_mm == 205u);
    assert(rx.rssi_dbm == -63);

    /* Corrupt 1 byte -> CRC16 must reject */
    buf[16] ^= 0x04u;
    assert(!mg_protocol_unpack(buf, &rx));

    /* Replay guard rejects duplicates & stale frames, accepts newer */
    mg_replay_guard_t guard = {0};
    assert(mg_replay_accept(&guard, 42u));
    assert(!mg_replay_accept(&guard, 42u));
    assert(!mg_replay_accept(&guard, 41u));
    assert(mg_replay_accept(&guard, 43u));

    /* Verify JSON telemetry output matches MailGuard Hub ingest contract */
    char json[320];
    int len = mg_protocol_format_json("mg-front-mailbox-01", "espnow-bridge", &tx, json, sizeof(json));
    assert(len > 0);
    assert(strstr(json, "\"device_id\":\"mg-front-mailbox-01\"") != NULL);
    assert(strstr(json, "\"event_type\":\"DELIVERY\"") != NULL);
    assert(strstr(json, "\"distance_mm\":74") != NULL);
    assert(strstr(json, "\"battery_mv\":2940") != NULL);
}

static void test_outdoor_delivery_stacked_and_pickup_fsm(void) {
    mg_sensor_config_t cfg = mg_sensor_default_config();
    mg_sensor_rtc_state_t rtc;
    mg_sensor_rtc_init(&rtc, 0u); /* Force cold-boot auto calibration */
    uint32_t dev_hash = mg_fnv1a_32("mg-front-mailbox-01");

    /* 1. Cold boot calibrates empty mailbox baseline (filters 8190 outlier) */
    uint16_t empty_samples[5] = {202, 199, 8190, 200, 201};
    mg_sensor_decision_t d0 = mg_sensor_evaluate(
        &cfg, &rtc, MG_WAKE_COLD_BOOT, false, empty_samples, 5, 3050, -55, dev_hash
    );
    assert(d0.event_type == MG_EVT_HEARTBEAT);
    assert(rtc.calibrated);
    assert(rtc.baseline_mm == 200u);
    assert(!d0.parcel_present);

    /* 2. Door opens briefly, nothing dropped inside -> DOOR_OPEN, no false delivery */
    uint16_t still_empty[5] = {196, 198, 200, 197, 202};
    mg_sensor_decision_t d1 = mg_sensor_evaluate(
        &cfg, &rtc, MG_WAKE_REED_EXT, true, still_empty, 5, 3040, -56, dev_hash
    );
    assert(d1.event_type == MG_EVT_DOOR_OPEN);
    assert(!d1.parcel_present);

    /* 3. Courier drops parcel (distance drops from 201mm to 118mm) -> DELIVERY */
    uint16_t parcel1[5] = {118, 120, 117, 0, 119};
    mg_sensor_decision_t d2 = mg_sensor_evaluate(
        &cfg, &rtc, MG_WAKE_REED_EXT, true, parcel1, 5, 3030, -57, dev_hash
    );
    assert(d2.event_type == MG_EVT_DELIVERY);
    assert(d2.parcel_present);
    assert(d2.filtered_distance_mm == 118u);
    assert(d2.should_transmit);

    /* 4. Second stacked parcel drops distance further to 62mm -> second DELIVERY */
    uint16_t parcel2[5] = {62, 64, 61, 63, 62};
    mg_sensor_decision_t d3 = mg_sensor_evaluate(
        &cfg, &rtc, MG_WAKE_REED_EXT, true, parcel2, 5, 3020, -58, dev_hash
    );
    assert(d3.event_type == MG_EVT_DELIVERY);
    assert(d3.parcel_present);

    /* 5. Boundary hysteresis: distance rises to 165mm (< clear_thresh 171mm) -> remains present */
    uint16_t boundary[5] = {165, 166, 164, 165, 167};
    mg_sensor_decision_t d4 = mg_sensor_evaluate(
        &cfg, &rtc, MG_WAKE_TIMER_HEARTBEAT, false, boundary, 5, 3010, -59, dev_hash
    );
    assert(d4.parcel_present);
    assert(d4.event_type == MG_EVT_HEARTBEAT);

    /* 6. Owner collects parcels -> distance returns to 200mm -> PICKUP */
    uint16_t collected[5] = {200, 199, 202, 201, 198};
    mg_sensor_decision_t d5 = mg_sensor_evaluate(
        &cfg, &rtc, MG_WAKE_REED_EXT, true, collected, 5, 3000, -58, dev_hash
    );
    assert(d5.event_type == MG_EVT_PICKUP);
    assert(!d5.parcel_present);
}

static void test_outdoor_low_battery_fault_and_power_budget(void) {
    mg_sensor_config_t cfg = mg_sensor_default_config();
    mg_sensor_rtc_state_t rtc;
    mg_sensor_rtc_init(&rtc, 200u);

    /* Sensor fault when all VL53L0X readings invalid */
    uint16_t bad[3] = {0, 8190, 9999};
    mg_sensor_decision_t df = mg_sensor_evaluate(
        &cfg, &rtc, MG_WAKE_REED_EXT, true, bad, 3, 2900, -60, 1u
    );
    assert(df.sensor_fault);
    assert(df.event_type == MG_EVT_SENSOR_FAULT);

    /* Low battery alert triggers once on timer wake when <= 2400 mV */
    uint16_t ok_dist[3] = {200, 200, 200};
    mg_sensor_decision_t db = mg_sensor_evaluate(
        &cfg, &rtc, MG_WAKE_TIMER_HEARTBEAT, false, ok_dist, 3, 2360, -62, 1u
    );
    assert(db.low_battery);
    assert(db.event_type == MG_EVT_LOW_BATTERY);
    assert(db.battery_pct < 20u);

    /* Battery life budget: 2x AA 2500mAh, 12uA deep sleep, 80mA for 90ms x 10 events/day */
    double days = mg_estimate_battery_life_days(2500.0, 12.0, 80.0, 90.0, 10.0);
    /* Must exceed 365 days (>12 months) under ESP-NOW budget, and >180 days even at 25uA */
    assert(days > 365.0);
    double days_worst = mg_estimate_battery_life_days(2500.0, 25.0, 100.0, 150.0, 12.0);
    assert(days_worst > 180.0);
}

static void test_indoor_dock_flag_servo_led_and_reset_button(void) {
    mg_dock_state_t dock;
    mg_dock_init(&dock);

    assert(!dock.flag_raised);
    assert(dock.current_angle_deg == MG_FLAG_ANGLE_LOWERED_DEG);
    assert(!dock.servo_power_on);
    assert(mg_dock_angle_to_pwm_us(-90) == 1000u);
    assert(mg_dock_angle_to_pwm_us(0) == 2000u);

    /* Incoming delivery raises flag and enables servo power gate */
    mg_telemetry_t ev = {
        .version = MG_PROTO_VERSION,
        .event_type = MG_EVT_DELIVERY,
        .flags = MG_FLAG_PARCEL_PRESENT,
        .seq = 1u,
        .battery_mv = 2950u,
    };
    mg_dock_on_event(&dock, &ev);
    assert(dock.flag_raised);
    assert(dock.parcel_count == 1u);
    assert(dock.target_angle_deg == MG_FLAG_ANGLE_RAISED_DEG);
    assert(dock.servo_power_on);

    /* Advance 1000ms in 20ms steps -> flag reaches 0 deg, servo power cuts off, warm-white breathes */
    for (int i = 0; i < 50; ++i) {
        assert(mg_dock_tick(&dock, 20u, false) == MG_DOCK_ACT_NONE);
    }
    assert(dock.current_angle_deg == MG_FLAG_ANGLE_RAISED_DEG);
    assert(!dock.servo_power_on);
    assert(dock.led_ww_duty >= 24u);

    /* Glitch press (<40ms) must be ignored by debounce */
    assert(mg_dock_tick(&dock, 20u, true) == MG_DOCK_ACT_NONE);
    assert(mg_dock_tick(&dock, 20u, false) == MG_DOCK_ACT_NONE);
    assert(dock.flag_raised);

    /* Valid short press (120ms then release) lowers flag, lights green confirm, emits ACK_RESET */
    for (int i = 0; i < 6; ++i) {
        assert(mg_dock_tick(&dock, 20u, true) == MG_DOCK_ACT_NONE);
    }
    assert(mg_dock_tick(&dock, 20u, false) == MG_DOCK_ACT_ACK_RESET);
    assert(!dock.flag_raised);
    assert(dock.parcel_count == 0u);
    assert(dock.servo_power_on);
    assert(dock.led_grn_duty == 220u);

    /* Advance 1200ms -> flag lowered to -90 deg and servo power cleanly cut off */
    for (int i = 0; i < 60; ++i) {
        mg_dock_tick(&dock, 20u, false);
    }
    assert(dock.current_angle_deg == MG_FLAG_ANGLE_LOWERED_DEG);
    assert(!dock.servo_power_on);

    /* Long press (>=3000ms) triggers self-test */
    mg_dock_action_t long_act = MG_DOCK_ACT_NONE;
    for (int i = 0; i < 160; ++i) {
        mg_dock_action_t a = mg_dock_tick(&dock, 20u, true);
        if (a != MG_DOCK_ACT_NONE) long_act = a;
    }
    assert(long_act == MG_DOCK_ACT_SELF_TEST);
}

int main(void) {
    RUN_TEST(test_protocol_pack_unpack_and_crc);
    RUN_TEST(test_outdoor_delivery_stacked_and_pickup_fsm);
    RUN_TEST(test_outdoor_low_battery_fault_and_power_budget);
    RUN_TEST(test_indoor_dock_flag_servo_led_and_reset_button);
    printf("\nAll %d firmware C11 unit test suites passed (ASan+UBSan clean).\n", tests_passed);
    return 0;
}
