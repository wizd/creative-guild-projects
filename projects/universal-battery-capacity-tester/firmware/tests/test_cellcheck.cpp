#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>

#include "cellcheck_algo.h"
#include "cellcheck_protocol.h"

using namespace cellcheck;

namespace {

int g_passed = 0;
int g_failed = 0;

void check_true(bool cond, const char* msg, int line) {
    if (cond) {
        ++g_passed;
    } else {
        ++g_failed;
        std::fprintf(stderr, "[FAIL] line %d: %s\n", line, msg);
    }
}

void check_near(float actual, float expected, float tol, const char* msg, int line) {
    if (std::fabs(actual - expected) <= tol) {
        ++g_passed;
    } else {
        ++g_failed;
        std::fprintf(stderr, "[FAIL] line %d: %s (actual=%.4f, expected=%.4f, tol=%.4f)\n",
                     line, msg, static_cast<double>(actual), static_cast<double>(expected),
                     static_cast<double>(tol));
    }
}

#define ASSERT_TRUE(c) check_true((c), #c, __LINE__)
#define ASSERT_NEAR(a, e, t) check_near((a), (e), (t), #a " ~= " #e, __LINE__)

void test_chemistry_auto_detection() {
    ASSERT_TRUE(detect_chemistry(0.05f) == Chemistry::UNKNOWN);
    ASSERT_TRUE(detect_chemistry(1.32f) == Chemistry::NIMH_1V2);
    ASSERT_TRUE(detect_chemistry(1.32f, 240.0f) == Chemistry::ALKALINE_1V5);  // High-IR worn alkaline
    ASSERT_TRUE(detect_chemistry(1.58f) == Chemistry::ALKALINE_1V5);
    ASSERT_TRUE(detect_chemistry(3.32f) == Chemistry::LIFEPO4_3V2);
    ASSERT_TRUE(detect_chemistry(4.18f) == Chemistry::LIION_3V7);
    ASSERT_TRUE(detect_chemistry(3.72f) == Chemistry::LIION_3V7);
    ASSERT_TRUE(detect_chemistry(4.80f) == Chemistry::UNKNOWN);
}

void test_two_step_dc_ir_algorithm() {
    // 18650 Li-ion with true 35 mOhm IR + 12 mOhm contact tare = 47 mOhm total
    // V_low(0.1A) = 4.1000 - 0.0047 = 4.0953V, V_high(0.5A) = 4.1000 - 0.0235 = 4.0765V
    const float ir_li = compute_two_step_dc_ir_mohm(4.0953f, 0.10f, 4.0765f, 0.50f, 12.0f);
    ASSERT_NEAR(ir_li, 35.0f, 0.5f);

    // Worn Alkaline cell: true 380 mOhm + 12 mOhm tare = 392 mOhm
    // V_low(0.1A) = 1.4608V, V_high(0.3A) = 1.3824V
    const float ir_alk = compute_two_step_dc_ir_mohm(1.4608f, 0.10f, 1.3824f, 0.30f, 12.0f);
    ASSERT_NEAR(ir_alk, 380.0f, 1.0f);

    // Guard invalid delta current (< 0.05A) and negative dV
    ASSERT_TRUE(compute_two_step_dc_ir_mohm(3.80f, 0.10f, 3.79f, 0.12f, 0.0f) < 0.0f);
    ASSERT_TRUE(compute_two_step_dc_ir_mohm(3.80f, 0.10f, 3.85f, 0.50f, 0.0f) < 0.0f);

    // Median filter rejects single-sample EMI spike
    const float noisy[5] = {3.751f, 3.750f, 4.199f, 3.749f, 3.752f};
    ASSERT_NEAR(median_filter(noisy, 5), 3.751f, 0.0005f);
}

void test_ntc_and_fan_curve() {
    // At 25C, R_ntc = 10k == R_pullup -> v_ratio = 0.5
    ASSERT_NEAR(ntc_voltage_ratio_to_celsius(0.50f), 25.0f, 0.1f);
    // At ~65C (Beta=3950, R_ntc ~ 2080 Ohm), v_ratio = 2080 / 12080 = 0.1722
    ASSERT_NEAR(ntc_voltage_ratio_to_celsius(0.1722f), 65.0f, 0.6f);
    // Shorted NTC fails safe high
    ASSERT_TRUE(ntc_voltage_ratio_to_celsius(0.001f) >= 100.0f);

    ASSERT_TRUE(compute_fan_pwm_percent(28.0f) == 0);
    ASSERT_TRUE(compute_fan_pwm_percent(35.0f) == 30);
    ASSERT_TRUE(compute_fan_pwm_percent(45.0f) == 65);
    ASSERT_TRUE(compute_fan_pwm_percent(60.0f) == 100);
}

void test_health_grading_matrix() {
    ASSERT_TRUE(evaluate_health_grade(Chemistry::LIION_3V7, 2500.0f, 35.0f) == HealthGrade::GRADE_A);
    ASSERT_TRUE(evaluate_health_grade(Chemistry::LIION_3V7, 1950.0f, 75.0f) == HealthGrade::GRADE_B);
    ASSERT_TRUE(evaluate_health_grade(Chemistry::LIION_3V7, 1300.0f, 140.0f) == HealthGrade::GRADE_C);
    ASSERT_TRUE(evaluate_health_grade(Chemistry::LIION_3V7, 900.0f, 40.0f) == HealthGrade::SCRAP);   // Low cap
    ASSERT_TRUE(evaluate_health_grade(Chemistry::LIION_3V7, 2500.0f, 220.0f) == HealthGrade::SCRAP); // High IR
    ASSERT_TRUE(evaluate_health_grade(Chemistry::NIMH_1V2, 1850.0f, 55.0f) == HealthGrade::GRADE_A);
    ASSERT_TRUE(evaluate_health_grade(Chemistry::LIFEPO4_3V2, 1400.0f, 48.0f) == HealthGrade::GRADE_A);
}

void test_full_discharge_fsm_and_cutoff_debounce() {
    ChannelController ctrl(1);
    ctrl.set_contact_tare_mohm(10.0f);
    ctrl.start_test(0.80f);  // 0.8A Li-ion discharge

    // Step 1: DETECTING (OCV 4.18V -> Li-ion)
    float cmd_i = ctrl.step(4.18f, 0.0f, 26.0f, 50);
    ASSERT_TRUE(ctrl.snapshot().chem == Chemistry::LIION_3V7);
    ASSERT_TRUE(ctrl.snapshot().state == ChannelState::IR_MEASURING);
    ASSERT_NEAR(cmd_i, 0.10f, 0.001f);

    // Step 2: Two-step IR pulse (true 40 mOhm + 10 mOhm tare = 50 mOhm)
    // Low pulse 150ms @ 0.10A -> V = 4.175V
    for (int k = 0; k < 3; ++k) {
        cmd_i = ctrl.step(4.175f, 0.10f, 26.5f, 50);
    }
    ASSERT_NEAR(cmd_i, 0.50f, 0.001f);
    // High pulse 150ms @ 0.50A -> V = 4.155V
    for (int k = 0; k < 3; ++k) {
        cmd_i = ctrl.step(4.155f, 0.50f, 27.0f, 50);
    }
    ASSERT_TRUE(ctrl.snapshot().state == ChannelState::DISCHARGING);
    ASSERT_NEAR(ctrl.snapshot().ir_mohm, 40.0f, 0.5f);
    ASSERT_NEAR(cmd_i, 0.80f, 0.001f);

    // Step 3: Constant-current discharge for 3 hours @ 0.80A -> 2400 mAh, avg 3.70V -> 8.88 Wh
    // Use 360 steps of 30s (30,000 ms)
    for (int s = 0; s < 360; ++s) {
        cmd_i = ctrl.step(3.70f, 0.80f, 38.0f, 30000);
        ASSERT_TRUE(ctrl.snapshot().state == ChannelState::DISCHARGING);
    }
    ASSERT_NEAR(ctrl.snapshot().capacity_mah, 2400.0f, 5.0f);
    ASSERT_NEAR(ctrl.snapshot().energy_wh, 8.88f, 0.05f);

    // Step 4: Single transient dip below 3.00V must NOT trip cutoff (debounce = 3 ticks)
    cmd_i = ctrl.step(2.98f, 0.80f, 39.0f, 100);
    ASSERT_TRUE(ctrl.snapshot().state == ChannelState::DISCHARGING);
    cmd_i = ctrl.step(3.05f, 0.80f, 39.0f, 100);
    ASSERT_TRUE(ctrl.snapshot().state == ChannelState::DISCHARGING);

    // Step 5: 3 consecutive ticks <= 3.00V cleanly complete discharge and assign Grade A
    cmd_i = ctrl.step(2.99f, 0.80f, 39.0f, 100);
    ASSERT_TRUE(ctrl.snapshot().state == ChannelState::DISCHARGING);
    cmd_i = ctrl.step(2.98f, 0.80f, 39.0f, 100);
    ASSERT_TRUE(ctrl.snapshot().state == ChannelState::DISCHARGING);
    cmd_i = ctrl.step(2.97f, 0.80f, 39.0f, 100);
    ASSERT_TRUE(ctrl.snapshot().state == ChannelState::DONE);
    ASSERT_NEAR(cmd_i, 0.0f, 0.001f);
    ASSERT_TRUE(ctrl.snapshot().grade == HealthGrade::GRADE_A);
}

void test_safety_protections_reverse_overtemp_overcurrent() {
    // 1. Reverse polarity protection
    ChannelController rp(2);
    rp.start_test(0.50f);
    float i_cmd = rp.step(-1.45f, 0.0f, 25.0f, 100);
    ASSERT_TRUE(rp.snapshot().state == ChannelState::REVERSE_POLARITY);
    ASSERT_NEAR(i_cmd, 0.0f, 0.001f);
    // Removing reversed cell restores EMPTY
    rp.step(0.0f, 0.0f, 25.0f, 100);
    ASSERT_TRUE(rp.snapshot().state == ChannelState::EMPTY);

    // 2. NTC Over-Temperature trip (>= 65C) + hysteresis recovery (<= 50C)
    ChannelController ot(3);
    ot.start_test(0.50f, Chemistry::NIMH_1V2);
    ot.step(1.30f, 0.0f, 30.0f, 50);
    i_cmd = ot.step(1.25f, 0.10f, 66.2f, 50);
    ASSERT_TRUE(ot.snapshot().state == ChannelState::FAULT_OVERTEMP);
    ASSERT_NEAR(i_cmd, 0.0f, 0.001f);
    // Still locked at 55C (hysteresis)
    i_cmd = ot.step(1.28f, 0.0f, 55.0f, 100);
    ASSERT_TRUE(ot.snapshot().state == ChannelState::FAULT_OVERTEMP);
    ASSERT_NEAR(i_cmd, 0.0f, 0.001f);
    // Recovers safely once cooled to <= 50C
    ot.step(1.28f, 0.0f, 49.5f, 100);
    ASSERT_TRUE(ot.snapshot().state == ChannelState::DONE);

    // 3. Over-current hardware fault (> 1.25A for 3 ticks)
    ChannelController oc(4);
    oc.start_test(0.50f, Chemistry::LIION_3V7);
    oc.step(4.00f, 0.0f, 25.0f, 50);
    for (int k = 0; k < 6; ++k) oc.step(3.95f, 0.30f, 25.0f, 50);  // Finish IR
    ASSERT_TRUE(oc.snapshot().state == ChannelState::DISCHARGING);
    oc.step(3.90f, 1.40f, 30.0f, 100);
    oc.step(3.90f, 1.42f, 30.0f, 100);
    i_cmd = oc.step(3.90f, 1.45f, 30.0f, 100);
    ASSERT_TRUE(oc.snapshot().state == ChannelState::FAULT_OVERCURRENT);
    ASSERT_NEAR(i_cmd, 0.0f, 0.001f);
}

void test_ndjson_protocol_roundtrip() {
    HostCommand cmd;
    ASSERT_TRUE(parse_host_command_json("{\"cmd\":\"START\",\"ch\":2,\"i_ma\":650,\"chem\":\"NIMH_1V2\"}", cmd));
    ASSERT_TRUE(cmd.type == HostCmdType::START);
    ASSERT_TRUE(cmd.ch == 2);
    ASSERT_NEAR(cmd.current_a, 0.65f, 0.001f);
    ASSERT_TRUE(cmd.chem == Chemistry::NIMH_1V2);

    ASSERT_TRUE(parse_host_command_json("{\"cmd\":\"STOP\",\"ch\":0}", cmd));
    ASSERT_TRUE(cmd.type == HostCmdType::STOP && cmd.ch == 0);

    ASSERT_TRUE(!parse_host_command_json("{\"cmd\":\"START\",\"ch\":9}", cmd));  // Out-of-range channel rejected
    ASSERT_TRUE(!parse_host_command_json("not json", cmd));

    ChannelSnapshot snaps[kNumChannels];
    for (int i = 0; i < kNumChannels; ++i) {
        snaps[i].ch = static_cast<uint8_t>(i + 1);
        snaps[i].state = ChannelState::DISCHARGING;
        snaps[i].chem = Chemistry::LIION_3V7;
        snaps[i].voltage_v = 3.742f;
        snaps[i].current_a = 0.800f;
        snaps[i].ir_mohm = 34.2f;
        snaps[i].capacity_mah = 1240.5f;
        snaps[i].energy_wh = 4.682f;
        snaps[i].temp_c = 36.4f;
        snaps[i].grade = HealthGrade::GRADE_A;
    }
    char out[1024];
    const size_t n = format_telemetry_ndjson(out, sizeof(out), 12500, 45, snaps);
    ASSERT_TRUE(n > 100);
    ASSERT_TRUE(std::strstr(out, "\"type\":\"telemetry\"") != nullptr);
    ASSERT_TRUE(std::strstr(out, "\"v_mv\":3742") != nullptr);
    ASSERT_TRUE(std::strstr(out, "\"ir_mohm\":34.2") != nullptr);
    ASSERT_TRUE(std::strstr(out, "\"grade\":\"A\"") != nullptr);
    ASSERT_TRUE(out[n - 1] == '\n');
}

}  // namespace

int main() {
    test_chemistry_auto_detection();
    test_two_step_dc_ir_algorithm();
    test_ntc_and_fan_curve();
    test_health_grading_matrix();
    test_full_discharge_fsm_and_cutoff_debounce();
    test_safety_protections_reverse_overtemp_overcurrent();
    test_ndjson_protocol_roundtrip();

    std::printf("CellCheck Pro Firmware Unit Tests: %d passed, %d failed\n", g_passed, g_failed);
    return (g_failed == 0) ? EXIT_SUCCESS : EXIT_FAILURE;
}
