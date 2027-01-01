#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <string>
#include <vector>

#include "power_allocator.hpp"
#include "thermal_manager.hpp"
#include "trickle_monitor.hpp"

using namespace dockpower;

namespace {

int g_failures = 0;

void expect(bool cond, const char* expr, const char* test_name, int line) {
    if (!cond) {
        std::fprintf(stderr, "[FAIL] %s:%d -> %s\n", test_name, line, expr);
        ++g_failures;
    }
}

#define EXPECT_TRUE(cond) expect((cond), #cond, __func__, __LINE__)
#define EXPECT_NEAR(a, b, eps) expect(std::fabs((a) - (b)) <= (eps), #a " ~= " #b, __func__, __LINE__)

float sum_limits(const AllocationDecision& d) {
    float s = 0.0f;
    for (float v : d.limit_w) s += v;
    return s;
}

ThermalDecision healthy_thermal(float budget_w = 140.0f) {
    ThermalDecision t{};
    t.stage = ThermalStage::NORMAL;
    t.max_temp_c = 42.0f;
    t.budget_ratio = budget_w / kMaxTotalPowerW;
    t.thermal_budget_w = budget_w;
    t.fan_pwm_pct = 25.0f;
    return t;
}

void test_ai_dynamic_balance_four_devices() {
    PowerAllocator alloc;
    alloc.set_mode(AllocationMode::AI_DYNAMIC_BALANCE);
    std::array<PortPolicy, 4> pol{};
    std::array<bool, 4> cut{};
    std::array<PortReading, 4> rd{};
    rd[0] = {true, 20.0f, 3.25f, 65.0f, 100.0f, PdProtocol::PD_3_0};
    rd[1] = {true, 9.0f, 3.0f, 27.0f, 30.0f, PdProtocol::PPS};
    rd[2] = {true, 9.0f, 1.33f, 12.0f, 20.0f, PdProtocol::PD_3_0};
    rd[3] = {true, 5.0f, 0.8f, 4.0f, 15.0f, PdProtocol::USB_5V};

    const auto d = alloc.compute(24.5f, healthy_thermal(), pol, rd, cut);
    EXPECT_TRUE(d.input_voltage_ok);
    EXPECT_TRUE(sum_limits(d) <= 140.01f);
    // Laptop (C1) receives elevated headroom when C4 is drawing only 4W
    EXPECT_TRUE(d.limit_w[0] >= 80.0f);
    EXPECT_TRUE(d.limit_w[1] >= 27.0f);
    EXPECT_TRUE(d.limit_w[2] >= 12.0f);
    EXPECT_TRUE(d.limit_w[3] >= 5.0f);
}

void test_ai_dynamic_hysteresis_prevents_flapping() {
    PowerAllocator alloc;
    std::array<PortPolicy, 4> pol{};
    std::array<bool, 4> cut{};
    std::array<PortReading, 4> rd{};
    rd[0] = {true, 20.0f, 3.0f, 60.0f, 100.0f, PdProtocol::PD_3_0};
    rd[1] = {true, 9.0f, 2.0f, 18.0f, 30.0f, PdProtocol::PPS};

    const auto d1 = alloc.compute(24.0f, healthy_thermal(), pol, rd, cut);
    EXPECT_TRUE(d1.renegotiation_triggered);

    // Minor 1W fluctuation should NOT trigger PD renegotiation
    rd[0].power_w = 61.0f;
    const auto d2 = alloc.compute(24.0f, healthy_thermal(), pol, rd, cut);
    EXPECT_TRUE(!d2.renegotiation_triggered);
    EXPECT_NEAR(d2.limit_w[0], d1.limit_w[0], 0.01f);
}

void test_single_port_priority_100w_mode() {
    PowerAllocator alloc;
    alloc.set_mode(AllocationMode::SINGLE_PORT_PRIORITY_100W);
    alloc.set_priority_port(0);
    std::array<PortPolicy, 4> pol{};
    std::array<bool, 4> cut{};
    std::array<PortReading, 4> rd{};
    rd[0] = {true, 20.0f, 4.5f, 90.0f, 100.0f, PdProtocol::PD_3_0};
    rd[1] = {true, 9.0f, 3.0f, 27.0f, 45.0f, PdProtocol::PPS};
    rd[2] = {true, 9.0f, 2.0f, 18.0f, 30.0f, PdProtocol::PD_3_0};
    rd[3] = {true, 5.0f, 1.0f, 5.0f, 15.0f, PdProtocol::USB_5V};

    const auto d = alloc.compute(26.0f, healthy_thermal(), pol, rd, cut);
    EXPECT_NEAR(d.limit_w[0], 100.0f, 0.2f);
    EXPECT_TRUE(sum_limits(d) <= 140.01f);
    EXPECT_TRUE(d.limit_w[1] + d.limit_w[2] + d.limit_w[3] <= 40.05f);
}

void test_night_quiet_caps_total_port_and_fan() {
    ThermalManager tm;
    const auto td = tm.update({52.0f, 54.0f, 1500, 1000}, AllocationMode::NIGHT_QUIET);
    EXPECT_TRUE(td.stage == ThermalStage::NORMAL);
    EXPECT_TRUE(td.fan_pwm_pct <= kNightMaxFanPwmPct + 0.01f);

    PowerAllocator alloc;
    alloc.set_mode(AllocationMode::NIGHT_QUIET);
    std::array<PortPolicy, 4> pol{};
    std::array<bool, 4> cut{};
    std::array<PortReading, 4> rd{};
    rd[0] = {true, 20.0f, 4.0f, 80.0f, 100.0f, PdProtocol::PD_3_0};
    rd[1] = {true, 9.0f, 3.0f, 27.0f, 45.0f, PdProtocol::PPS};

    const auto d = alloc.compute(24.0f, td, pol, rd, cut);
    EXPECT_NEAR(d.effective_total_cap_w, kNightTotalPowerW, 0.01f);
    EXPECT_TRUE(d.limit_w[0] <= kNightSinglePortPowerW + 0.01f);
    EXPECT_TRUE(sum_limits(d) <= kNightTotalPowerW + 0.05f);
}

void test_per_port_user_limit_and_disable_switch() {
    PowerAllocator alloc;
    std::array<PortPolicy, 4> pol{};
    pol[0].user_max_w = 45.0f;
    pol[1].enabled = false;
    std::array<bool, 4> cut{};
    std::array<PortReading, 4> rd{};
    rd[0] = {true, 20.0f, 3.0f, 60.0f, 100.0f, PdProtocol::PD_3_0};
    rd[1] = {true, 9.0f, 2.0f, 18.0f, 30.0f, PdProtocol::PPS};

    const auto d = alloc.compute(24.0f, healthy_thermal(), pol, rd, cut);
    EXPECT_TRUE(d.limit_w[0] <= 45.01f);
    EXPECT_TRUE(!d.output_enable[1]);
    EXPECT_NEAR(d.limit_w[1], 0.0f, 0.01f);
}

void test_input_selv_voltage_guard() {
    PowerAllocator alloc;
    std::array<PortPolicy, 4> pol{};
    std::array<bool, 4> cut{};
    std::array<PortReading, 4> rd{};
    rd[0] = {true, 20.0f, 3.0f, 60.0f, 100.0f, PdProtocol::PD_3_0};

    const auto uv = alloc.compute(19.5f, healthy_thermal(), pol, rd, cut);
    EXPECT_TRUE(!uv.input_voltage_ok);
    EXPECT_NEAR(sum_limits(uv), 0.0f, 0.01f);
    EXPECT_TRUE(!uv.output_enable[0]);

    const auto ov = alloc.compute(31.2f, healthy_thermal(), pol, rd, cut);
    EXPECT_TRUE(!ov.input_voltage_ok);
    EXPECT_NEAR(sum_limits(ov), 0.0f, 0.01f);
}

void test_thermal_stepped_derating_and_hysteresis() {
    ThermalManager tm;
    auto d = tm.update({50.0f, 52.0f, 2200, 1000}, AllocationMode::AI_DYNAMIC_BALANCE);
    EXPECT_TRUE(d.stage == ThermalStage::NORMAL);
    EXPECT_NEAR(d.thermal_budget_w, 140.0f, 0.01f);

    // Enter Stage 1 at 65 C
    d = tm.update({65.5f, 60.0f, 3500, 1000}, AllocationMode::AI_DYNAMIC_BALANCE);
    EXPECT_TRUE(d.stage == ThermalStage::DERATE_STAGE1);
    EXPECT_NEAR(d.thermal_budget_w, 112.0f, 0.01f);

    // Hysteresis: 63 C stays in Stage 1 (> 62 C exit threshold)
    d = tm.update({63.0f, 58.0f, 3400, 1000}, AllocationMode::AI_DYNAMIC_BALANCE);
    EXPECT_TRUE(d.stage == ThermalStage::DERATE_STAGE1);

    // Escalate to Stage 2 at 76 C
    d = tm.update({76.0f, 70.0f, 4500, 1000}, AllocationMode::AI_DYNAMIC_BALANCE);
    EXPECT_TRUE(d.stage == ThermalStage::DERATE_STAGE2);
    EXPECT_NEAR(d.thermal_budget_w, 77.0f, 0.01f);
    EXPECT_NEAR(d.fan_pwm_pct, 100.0f, 0.01f);

    // Escalate to Critical Shutdown at 85.5 C
    d = tm.update({85.5f, 78.0f, 4800, 1000}, AllocationMode::AI_DYNAMIC_BALANCE);
    EXPECT_TRUE(d.stage == ThermalStage::CRITICAL_SHUTDOWN);
    EXPECT_TRUE(d.emergency_cutoff);
    EXPECT_NEAR(d.thermal_budget_w, 0.0f, 0.01f);

    // Must remain latched in CRITICAL_SHUTDOWN at 65 C until below 60 C
    d = tm.update({65.0f, 62.0f, 4800, 1000}, AllocationMode::AI_DYNAMIC_BALANCE);
    EXPECT_TRUE(d.stage == ThermalStage::CRITICAL_SHUTDOWN);
    EXPECT_TRUE(d.emergency_cutoff);

    // Recovers cleanly below 60 C
    d = tm.update({58.0f, 55.0f, 3800, 1000}, AllocationMode::AI_DYNAMIC_BALANCE);
    EXPECT_TRUE(d.stage == ThermalStage::NORMAL);
    EXPECT_TRUE(!d.emergency_cutoff);
}

void test_ntc_fault_and_fan_stall_failsafe() {
    ThermalManager tm;
    // Open/short thermistor reading (200 C) triggers immediate emergency shutdown
    auto d = tm.update({200.0f, 40.0f, 2000, 1000}, AllocationMode::AI_DYNAMIC_BALANCE);
    EXPECT_TRUE(d.ntc_fault);
    EXPECT_TRUE(d.emergency_cutoff);
    EXPECT_NEAR(d.thermal_budget_w, 0.0f, 0.01f);

    // Fan stall detection lowers derating thresholds by 10 C (Stage 1 triggers at 55 C instead of 65 C)
    tm.reset();
    // Prime last_pwm >= 30% at 50 C
    d = tm.update({50.0f, 50.0f, 2500, 1000}, AllocationMode::AI_DYNAMIC_BALANCE);
    EXPECT_TRUE(d.fan_pwm_pct >= 30.0f);
    // Simulate 5 seconds of 0 RPM stall at 57 C
    for (int i = 0; i < 5; ++i) {
        d = tm.update({57.0f, 56.0f, 0, 1000}, AllocationMode::AI_DYNAMIC_BALANCE);
    }
    EXPECT_TRUE(d.fan_stall_fault);
    EXPECT_TRUE(d.stage == ThermalStage::DERATE_STAGE1);
    EXPECT_NEAR(d.thermal_budget_w, 112.0f, 0.01f);
}

void test_trickle_full_notification_and_battery_protect_cutoff() {
    TrickleMonitor mon;
    PortPolicy pol{};
    pol.battery_protect_cutoff = true;

    // 1) Fast charge at 65W
    PortReading rd{true, 20.0f, 3.25f, 65.0f, 100.0f, PdProtocol::PD_3_0};
    auto st = mon.update_port(0, rd, pol, 10);
    EXPECT_TRUE(st.phase == ChargePhase::FAST_CHARGE);
    EXPECT_TRUE(!st.newly_full_event);

    // 2) Taper at 20W
    rd.current_a = 1.0f;
    rd.power_w = 20.0f;
    st = mon.update_port(0, rd, pol, 10);
    EXPECT_TRUE(st.phase == ChargePhase::TAPER);

    // 3) Trickle at 2.4W for 110s -> still confirming
    rd.voltage_v = 20.0f;
    rd.current_a = 0.12f;
    rd.power_w = 2.4f;
    st = mon.update_port(0, rd, pol, 110);
    EXPECT_TRUE(st.phase == ChargePhase::TAPER);
    EXPECT_TRUE(!st.newly_full_event);

    // 4) Cross 120s threshold -> emits one-shot full event AND requests battery-protect cutoff
    st = mon.update_port(0, rd, pol, 15);
    EXPECT_TRUE(st.newly_full_event);
    EXPECT_TRUE(st.phase == ChargePhase::PROTECT_CUTOFF);
    EXPECT_TRUE(st.cutoff_requested);

    // 5) Subsequent tick does not re-emit duplicate notification
    st = mon.update_port(0, rd, pol, 10);
    EXPECT_TRUE(!st.newly_full_event);
    EXPECT_TRUE(st.cutoff_requested);

    // 6) Unplug resets port cleanly
    rd.connected = false;
    rd.current_a = 0.0f;
    rd.power_w = 0.0f;
    st = mon.update_port(0, rd, pol, 1);
    EXPECT_TRUE(st.phase == ChargePhase::IDLE);
    EXPECT_TRUE(!st.cutoff_requested);
}

void test_end_to_end_thermal_derating_allocation() {
    ThermalManager tm;
    PowerAllocator alloc;
    std::array<PortPolicy, 4> pol{};
    std::array<bool, 4> cut{};
    std::array<PortReading, 4> rd{};
    rd[0] = {true, 20.0f, 4.5f, 90.0f, 100.0f, PdProtocol::PD_3_0};
    rd[1] = {true, 9.0f, 3.0f, 27.0f, 30.0f, PdProtocol::PPS};
    rd[2] = {true, 9.0f, 2.0f, 18.0f, 20.0f, PdProtocol::PD_3_0};

    // Hot chassis (78 C -> Stage 2: 77 W max)
    const auto td = tm.update({78.0f, 76.5f, 4200, 1000}, AllocationMode::AI_DYNAMIC_BALANCE);
    const auto dec = alloc.compute(25.0f, td, pol, rd, cut);
    EXPECT_NEAR(dec.effective_total_cap_w, 77.0f, 0.01f);
    EXPECT_TRUE(sum_limits(dec) <= 77.05f);
    EXPECT_TRUE(dec.limit_w[0] > 0.0f && dec.limit_w[1] > 0.0f && dec.limit_w[2] > 0.0f);
}

} // namespace

int main() {
    const std::vector<std::pair<std::string, std::function<void()>>> tests = {
        {"test_ai_dynamic_balance_four_devices", test_ai_dynamic_balance_four_devices},
        {"test_ai_dynamic_hysteresis_prevents_flapping", test_ai_dynamic_hysteresis_prevents_flapping},
        {"test_single_port_priority_100w_mode", test_single_port_priority_100w_mode},
        {"test_night_quiet_caps_total_port_and_fan", test_night_quiet_caps_total_port_and_fan},
        {"test_per_port_user_limit_and_disable_switch", test_per_port_user_limit_and_disable_switch},
        {"test_input_selv_voltage_guard", test_input_selv_voltage_guard},
        {"test_thermal_stepped_derating_and_hysteresis", test_thermal_stepped_derating_and_hysteresis},
        {"test_ntc_fault_and_fan_stall_failsafe", test_ntc_fault_and_fan_stall_failsafe},
        {"test_trickle_full_notification_and_battery_protect_cutoff", test_trickle_full_notification_and_battery_protect_cutoff},
        {"test_end_to_end_thermal_derating_allocation", test_end_to_end_thermal_derating_allocation},
    };

    for (const auto& [name, fn] : tests) {
        const int before = g_failures;
        fn();
        std::printf("[%s] %s\n", (g_failures == before) ? "PASS" : "FAIL", name.c_str());
    }

    std::printf("Summary: %zu test suites executed, %d assertion failures.\n", tests.size(), g_failures);
    return g_failures == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
