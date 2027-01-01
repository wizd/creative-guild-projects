#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

#include "airgauge_units.h"
#include "airgauge_presets.h"
#include "airgauge_filter.h"
#include "airgauge_fsm.h"
#include "airgauge_protocol.h"

static int g_tests_run = 0;
static int g_tests_passed = 0;

#define ASSERT_NEAR(actual, expected, tol) do { \
    double _a = (actual); \
    double _e = (expected); \
    if (fabs(_a - _e) > (tol)) { \
        fprintf(stderr, "FAIL %s:%d: got %.6f, expected %.6f (tol %.6f)\n", __FILE__, __LINE__, _a, _e, (tol)); \
        return 1; \
    } \
} while (0)

#define ASSERT_TRUE(cond) do { \
    if (!(cond)) { \
        fprintf(stderr, "FAIL %s:%d: condition false: %s\n", __FILE__, __LINE__, #cond); \
        return 1; \
    } \
} while (0)

static int test_unit_conversions(void) {
    /* 36.0 PSI -> kPa, BAR, kg/cm2 and lossless round-trip */
    double kpa = airgauge_to_kpa(36.0, AIRGAUGE_UNIT_PSI);
    ASSERT_NEAR(kpa, 248.21126, 0.001);
    ASSERT_NEAR(airgauge_from_kpa(kpa, AIRGAUGE_UNIT_PSI), 36.0, 1e-6);
    ASSERT_NEAR(airgauge_from_kpa(kpa, AIRGAUGE_UNIT_BAR), 2.48211, 1e-4);
    ASSERT_NEAR(airgauge_from_kpa(kpa, AIRGAUGE_UNIT_KG_CM2), 2.53105, 1e-4);

    /* Cross-conversions: 1 BAR == 100 kPa == 14.50377 PSI == 1.019716 kg/cm2 */
    ASSERT_NEAR(airgauge_convert(1.0, AIRGAUGE_UNIT_BAR, AIRGAUGE_UNIT_PSI), 14.50377, 1e-4);
    ASSERT_NEAR(airgauge_convert(1.0, AIRGAUGE_UNIT_BAR, AIRGAUGE_UNIT_KPA), 100.0, 1e-6);
    ASSERT_NEAR(airgauge_convert(1.0, AIRGAUGE_UNIT_BAR, AIRGAUGE_UNIT_KG_CM2), 1.019716, 1e-4);

    /* Formatting checks */
    char buf[32];
    airgauge_format_pressure(airgauge_to_kpa(36.0, AIRGAUGE_UNIT_PSI), AIRGAUGE_UNIT_PSI, buf, sizeof(buf));
    ASSERT_TRUE(strcmp(buf, "36.0 PSI") == 0);
    airgauge_format_pressure(250.0, AIRGAUGE_UNIT_BAR, buf, sizeof(buf));
    ASSERT_TRUE(strcmp(buf, "2.50 BAR") == 0);
    airgauge_format_pressure(250.0, AIRGAUGE_UNIT_KPA, buf, sizeof(buf));
    ASSERT_TRUE(strcmp(buf, "250 kPa") == 0);
    airgauge_format_pressure(98.0665, AIRGAUGE_UNIT_KG_CM2, buf, sizeof(buf));
    ASSERT_TRUE(strcmp(buf, "1.00 kg/cm2") == 0);
    return 0;
}

static int test_factory_and_custom_presets(void) {
    airgauge_preset_store_t store;
    airgauge_presets_init_factory(&store);
    ASSERT_TRUE(store.count == 5);

    const double expected_psi[5] = { 36.0, 38.0, 85.0, 40.0, 8.0 };
    for (size_t i = 0; i < 5; ++i) {
        ASSERT_TRUE(airgauge_presets_select(&store, i));
        const airgauge_preset_t *p = airgauge_presets_active(&store);
        ASSERT_TRUE(p != NULL);
        ASSERT_NEAR(airgauge_from_kpa(p->target_kpa, AIRGAUGE_UNIT_PSI), expected_psi[i], 1e-4);
    }

    /* Clamping within preset limits */
    airgauge_presets_select(&store, AIRGAUGE_PRESET_BASKETBALL);
    airgauge_presets_set_target_kpa(&store, airgauge_to_kpa(99.0, AIRGAUGE_UNIT_PSI));
    ASSERT_NEAR(airgauge_from_kpa(airgauge_presets_active(&store)->target_kpa, AIRGAUGE_UNIT_PSI), 15.0, 1e-4);

    /* Custom vehicle profile */
    ASSERT_TRUE(airgauge_presets_add_custom(&store, "EV Rear", airgauge_to_kpa(42.0, AIRGAUGE_UNIT_PSI),
                                            airgauge_to_kpa(25.0, AIRGAUGE_UNIT_PSI),
                                            airgauge_to_kpa(55.0, AIRGAUGE_UNIT_PSI),
                                            AIRGAUGE_UNIT_BAR));
    ASSERT_TRUE(store.count == 6);
    airgauge_presets_select(&store, 5);
    ASSERT_TRUE(strcmp(airgauge_presets_active(&store)->name, "EV Rear") == 0);
    ASSERT_NEAR(airgauge_from_kpa(airgauge_presets_active(&store)->target_kpa, AIRGAUGE_UNIT_PSI), 42.0, 1e-4);
    return 0;
}

static int test_xgzp6847a_and_two_point_calibration(void) {
    double kpa = 0.0;
    /* 0.5V = 0 kPa, 2.5V = 500 kPa, 4.5V = 1000 kPa */
    ASSERT_TRUE(airgauge_xgzp6847a_volts_to_kpa(0.5, &kpa));
    ASSERT_NEAR(kpa, 0.0, 1e-6);
    ASSERT_TRUE(airgauge_xgzp6847a_volts_to_kpa(2.5, &kpa));
    ASSERT_NEAR(kpa, 500.0, 1e-6);
    ASSERT_TRUE(airgauge_xgzp6847a_volts_to_kpa(4.5, &kpa));
    ASSERT_NEAR(kpa, 1000.0, 1e-6);

    /* Open wire (<0.2V) and short to 5V (>4.8V) must be flagged as sensor faults */
    ASSERT_TRUE(!airgauge_xgzp6847a_volts_to_kpa(0.05, &kpa));
    ASSERT_TRUE(!airgauge_xgzp6847a_volts_to_kpa(4.92, &kpa));

    /* Two-point calibration: zero drift +4.2 kPa, reference 344.74 kPa (50 PSI) reads 335.0 kPa raw */
    airgauge_cal_t cal;
    airgauge_cal_init_default(&cal);
    ASSERT_TRUE(airgauge_cal_set_two_point(&cal, 4.2, 335.0, 344.73786));
    ASSERT_NEAR(airgauge_cal_apply(&cal, 4.2), 0.0, 1e-4);
    ASSERT_NEAR(airgauge_cal_apply(&cal, 335.0), 344.73786, 1e-4);

    /* Implausible calibration (>20% span error) must be rejected */
    ASSERT_TRUE(!airgauge_cal_set_two_point(&cal, 0.0, 100.0, 344.73786));
    return 0;
}

static int test_motor_pulsation_filtering(void) {
    airgauge_filter_t flt;
    airgauge_filter_init(&flt, 0.30, 0.10);

    /* True pressure 220 kPa + 18 kPa sinusoidal piston ripple + occasional 65 kPa piston spike */
    double max_err = 0.0;
    for (int i = 0; i < 200; ++i) {
        double ripple = 18.0 * sin(i * 1.15);
        double spike = (i % 13 == 0) ? 65.0 : 0.0;
        double out = airgauge_filter_update(&flt, 220.0 + ripple + spike, true);
        if (i >= 60) {
            double err = fabs(out - 220.0);
            if (err > max_err) max_err = err;
        }
    }
    /* 7-tap Median + EMA (0.10) must suppress 65 kPa spikes and 18 kPa ripple below 5.5 kPa (<0.8 PSI) */
    ASSERT_TRUE(max_err < 5.5);
    return 0;
}

static int test_fsm_auto_shutoff_and_hysteresis(void) {
    airgauge_fsm_t fsm;
    airgauge_fsm_init(&fsm, NULL);
    double target_kpa = airgauge_to_kpa(36.0, AIRGAUGE_UNIT_PSI); /* 248.21 kPa */

    /* Prime filter at 28.0 PSI (193.05 kPa) */
    double tire_kpa = airgauge_to_kpa(28.0, AIRGAUGE_UNIT_PSI);
    for (int i = 0; i < 10; ++i) {
        airgauge_fsm_tick(&fsm, 20, tire_kpa, true, 12.0);
    }
    ASSERT_TRUE(airgauge_fsm_start(&fsm, target_kpa));
    ASSERT_TRUE(fsm.state == AIRGAUGE_STATE_INFLATING);
    ASSERT_TRUE(fsm.pump_on);

    /* Simulate inflation with piston pulsation + 4.5 kPa hose backpressure while pump runs */
    int steps = 0;
    while (fsm.state != AIRGAUGE_STATE_TARGET_REACHED && steps < 4000) {
        if (fsm.pump_on) {
            tire_kpa += 0.12; /* ~6 kPa/sec */
        }
        double pulsation = fsm.pump_on ? (12.0 * sin(steps * 1.1) + 4.5) : 0.0;
        airgauge_fsm_tick(&fsm, 20, tire_kpa + pulsation, true, 11.7);
        steps++;
    }

    ASSERT_TRUE(fsm.state == AIRGAUGE_STATE_TARGET_REACHED);
    ASSERT_TRUE(!fsm.pump_on);
    /* Final tire pressure must be within +/- 0.6 PSI (~4.1 kPa) of 36.0 PSI target */
    ASSERT_NEAR(fsm.settled_kpa, target_kpa, 4.1);

    /* Hysteresis check: restarting at 35.7 PSI (within 0.5 PSI deadband) must NOT chatter pump */
    airgauge_fsm_stop(&fsm);
    double within_deadband = target_kpa - airgauge_to_kpa(0.3, AIRGAUGE_UNIT_PSI);
    for (int i = 0; i < 20; ++i) {
        airgauge_fsm_tick(&fsm, 20, within_deadband, true, 11.9);
    }
    ASSERT_TRUE(airgauge_fsm_start(&fsm, target_kpa));
    ASSERT_TRUE(fsm.state == AIRGAUGE_STATE_TARGET_REACHED);
    ASSERT_TRUE(!fsm.pump_on);
    return 0;
}

static int test_fsm_10min_overheat_timeout_protection(void) {
    airgauge_fsm_t fsm;
    airgauge_fsm_init(&fsm, NULL);
    double target_kpa = airgauge_to_kpa(85.0, AIRGAUGE_UNIT_PSI);

    /* Pressure stuck at 20 PSI (e.g. disconnected chuck or leaky tire) */
    double stuck_kpa = airgauge_to_kpa(20.0, AIRGAUGE_UNIT_PSI);
    airgauge_fsm_tick(&fsm, 20, stuck_kpa, true, 11.8);
    ASSERT_TRUE(airgauge_fsm_start(&fsm, target_kpa));

    /* Advance 599 seconds: pump should still be running */
    for (int s = 0; s < 599; ++s) {
        airgauge_fsm_tick(&fsm, 1000, stuck_kpa, true, 11.5);
    }
    ASSERT_TRUE(fsm.state == AIRGAUGE_STATE_INFLATING);
    ASSERT_TRUE(fsm.pump_on);

    /* Cross 600,000 ms (10 minutes): MUST cut off and lock out for cooldown */
    airgauge_fsm_tick(&fsm, 1000, stuck_kpa, true, 11.5);
    ASSERT_TRUE(fsm.state == AIRGAUGE_STATE_FAULT_TIMEOUT);
    ASSERT_TRUE(!fsm.pump_on);
    ASSERT_TRUE(fsm.cooldown_remaining_ms == AIRGAUGE_DEFAULT_COOLDOWN_MS);
    ASSERT_TRUE(!airgauge_fsm_start(&fsm, target_kpa));
    ASSERT_TRUE(!airgauge_fsm_clear_fault(&fsm));

    /* After 120s cooldown expires, fault can be cleared */
    airgauge_fsm_tick(&fsm, 120000, stuck_kpa, true, 11.8);
    ASSERT_TRUE(fsm.cooldown_remaining_ms == 0);
    ASSERT_TRUE(airgauge_fsm_clear_fault(&fsm));
    ASSERT_TRUE(fsm.state == AIRGAUGE_STATE_IDLE);
    return 0;
}

static int test_fsm_3s_uvlo_overpressure_and_sensor_faults(void) {
    airgauge_fsm_t fsm;
    airgauge_fsm_init(&fsm, NULL);
    double target_kpa = airgauge_to_kpa(38.0, AIRGAUGE_UNIT_PSI);

    /* 1. 3S Battery UVLO warning (<9.9V) and hard cutoff (<9.6V) */
    airgauge_fsm_tick(&fsm, 20, 150.0, true, 10.8);
    ASSERT_TRUE(airgauge_fsm_start(&fsm, target_kpa));
    airgauge_fsm_tick(&fsm, 20, 155.0, true, 9.8);
    ASSERT_TRUE(fsm.low_battery_warn);
    ASSERT_TRUE(fsm.state == AIRGAUGE_STATE_INFLATING);

    airgauge_fsm_tick(&fsm, 20, 160.0, true, 9.5);
    ASSERT_TRUE(fsm.state == AIRGAUGE_STATE_FAULT_UNDERVOLTAGE);
    ASSERT_TRUE(!fsm.pump_on);
    /* Cannot clear below 10.5V recovery hysteresis */
    ASSERT_TRUE(!airgauge_fsm_clear_fault(&fsm));
    airgauge_fsm_tick(&fsm, 20, 160.0, true, 11.2);
    ASSERT_TRUE(airgauge_fsm_clear_fault(&fsm));

    /* 2. Sensor disconnect fault immediately kills pump */
    ASSERT_TRUE(airgauge_fsm_start(&fsm, target_kpa));
    airgauge_fsm_tick(&fsm, 20, 0.0, false, 11.8);
    ASSERT_TRUE(fsm.state == AIRGAUGE_STATE_FAULT_SENSOR);
    ASSERT_TRUE(!fsm.pump_on);
    ASSERT_TRUE(airgauge_fsm_clear_fault(&fsm));

    /* 3. Overpressure hard cap (>135 PSI / 930.8 kPa) */
    airgauge_filter_reset(&fsm.filter);
    airgauge_fsm_tick(&fsm, 20, 950.0, true, 12.0);
    ASSERT_TRUE(fsm.state == AIRGAUGE_STATE_FAULT_OVERPRESSURE);
    ASSERT_TRUE(!fsm.pump_on);

    /* 4. Telemetry JSON output check */
    char json[256];
    size_t n = airgauge_proto_format_telemetry(&fsm, AIRGAUGE_UNIT_PSI, 12345, json, sizeof(json));
    ASSERT_TRUE(n > 20);
    ASSERT_TRUE(strstr(json, "\"state\":\"FAULT_OVERPRESSURE\"") != NULL);
    ASSERT_TRUE(strstr(json, "\"pump\":false") != NULL);
    return 0;
}

static void run_test(const char *name, int (*fn)(void)) {
    g_tests_run++;
    if (fn() == 0) {
        g_tests_passed++;
        printf("[PASS] %s\n", name);
    } else {
        printf("[FAIL] %s\n", name);
    }
}

int main(void) {
    run_test("test_unit_conversions", test_unit_conversions);
    run_test("test_factory_and_custom_presets", test_factory_and_custom_presets);
    run_test("test_xgzp6847a_and_two_point_calibration", test_xgzp6847a_and_two_point_calibration);
    run_test("test_motor_pulsation_filtering", test_motor_pulsation_filtering);
    run_test("test_fsm_auto_shutoff_and_hysteresis", test_fsm_auto_shutoff_and_hysteresis);
    run_test("test_fsm_10min_overheat_timeout_protection", test_fsm_10min_overheat_timeout_protection);
    run_test("test_fsm_3s_uvlo_overpressure_and_sensor_faults", test_fsm_3s_uvlo_overpressure_and_sensor_faults);

    printf("\nAirGauge Firmware Core Unit Tests: %d/%d passed\n", g_tests_passed, g_tests_run);
    return (g_tests_passed == g_tests_run) ? 0 : 1;
}
