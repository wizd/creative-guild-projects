#include <cmath>
#include <cstdio>
#include <cstring>
#include <iostream>
#include <random>
#include <string>

#include "brewflow/battery_monitor.hpp"
#include "brewflow/ble_protocol.hpp"
#include "brewflow/brew_fsm.hpp"
#include "brewflow/flow_estimator.hpp"
#include "brewflow/weight_filter.hpp"
#include "brewflow/ws_protocol.hpp"

namespace {

int g_passed = 0;
int g_failed = 0;

void check(bool cond, const char* name, const std::string& detail = "") {
  if (cond) {
    ++g_passed;
    std::cout << "  [PASS] " << name << "\n";
  } else {
    ++g_failed;
    std::cerr << "  [FAIL] " << name << (detail.empty() ? "" : (" — " + detail)) << "\n";
  }
}

void test_median_kalman_01g_and_spike_rejection() {
  brewflow::WeightFilter wf;
  wf.reset(0.0);

  // Feed 160 samples (2 seconds at 80Hz) around 285.20g with realistic HX711 noise (+/-0.04g)
  // plus two huge +/-25g EMI spikes that the 5-point moving median MUST reject.
  std::mt19937 rng(42);
  std::normal_distribution<double> noise(0.0, 0.03);
  int flicker_count = 0;
  double prev_disp = 0.0;
  for (int i = 0; i < 160; ++i) {
    double sample = 285.20 + noise(rng);
    if (i == 90) sample += 28.0;   // EMI spike +28g
    if (i == 125) sample -= 24.0;  // EMI spike -24g
    wf.update(sample);
    if (i >= 80) {
      if (std::fabs(wf.display_weight_g() - prev_disp) > 1e-6 && i > 80) {
        ++flicker_count;
      }
      prev_disp = wf.display_weight_g();
    }
  }
  check(std::fabs(wf.display_weight_g() - 285.2) < 0.01,
        "WeightFilter: converges to 285.2g (0.1g accuracy) despite EMI spikes",
        "got " + std::to_string(wf.display_weight_g()));
  check(flicker_count == 0,
        "WeightFilter: zero 0.1g display flicker in steady state",
        "flickers=" + std::to_string(flicker_count));
  check(wf.is_stable(), "WeightFilter: reports stable in steady state");

  // Zero-snap test
  wf.reset(0.0);
  for (int i = 0; i < 40; ++i) {
    wf.update((i % 2 == 0) ? 0.04 : -0.04);
  }
  check(wf.display_weight_g() == 0.0, "WeightFilter: zero-snaps micro-drift within +/-0.08g");
}

void test_flow_rate_differentiation() {
  brewflow::FlowEstimator fe(40, 0.3);
  fe.reset();

  // Simulate constant 4.8 g/s pour at 80Hz (12.5ms steps) with small measurement noise
  std::mt19937 rng(7);
  std::normal_distribution<double> noise(0.0, 0.02);
  double flow = 0.0;
  for (int i = 0; i < 240; ++i) {
    const uint32_t t_ms = static_cast<uint32_t>(std::lround(i * 12.5));
    const double w = 4.8 * (t_ms / 1000.0) + noise(rng);
    flow = fe.update(t_ms, w);
  }
  check(std::fabs(flow - 4.8) <= 0.15,
        "FlowEstimator: tracks constant 4.8 g/s pour within +/-0.15 g/s",
        "got " + std::to_string(flow));

  // Stop pouring -> flow rate must settle back to 0.0 g/s
  const double held_w = 4.8 * 3.0;
  for (int i = 240; i < 440; ++i) {
    const uint32_t t_ms = static_cast<uint32_t>(std::lround(i * 12.5));
    flow = fe.update(t_ms, held_w + noise(rng));
  }
  check(flow < 0.05,
        "FlowEstimator: returns to 0.0 g/s after pour stops",
        "got " + std::to_string(flow));
}

void test_tare_calibration_and_auto_pour_fsm() {
  brewflow::CalibrationData cal{};
  cal.zero_offset = 100000;
  cal.counts_per_gram = 420.0;
  cal.max_gross_grams = 1000.0;

  brewflow::BrewScaleEngine engine(brewflow::ScaleConfig{}, cal);

  // Calibrate with 200.0g reference weight (true counts_per_gram = 435.0)
  const int32_t cal_raw = cal.zero_offset + static_cast<int32_t>(200.0 * 435.0);
  check(engine.calibrate_known_mass(cal_raw, 200.0), "BrewScaleEngine: known-mass calibration succeeds");
  check(std::fabs(engine.calibration().counts_per_gram - 435.0) < 0.01,
        "BrewScaleEngine: calibrated counts_per_gram == 435.0");

  // Place 320g server + V60 dripper + 18g coffee -> tare to 0.0g
  const int32_t vessel_raw = cal.zero_offset + static_cast<int32_t>(338.0 * 435.0);
  engine.tare(vessel_raw);
  engine.arm_auto_brew();
  check(engine.state() == brewflow::BrewState::ARMED, "FSM: enters ARMED state");

  // 1 second idle at 0g -> must remain ARMED, timer stays 0
  uint32_t t = 0;
  brewflow::TelemetrySample s{};
  for (int i = 0; i < 80; ++i) {
    t = static_cast<uint32_t>(std::lround(i * 12.5));
    s = engine.process_sample(vessel_raw, t, 4050, false);
  }
  check(s.state == brewflow::BrewState::ARMED && s.timer_ms == 0,
        "FSM: stays ARMED with timer=0 before water hits");

  // Begin 5.0 g/s pour for 5 seconds (0 -> 25g bloom)
  for (int i = 0; i < 400; ++i) {
    t += 12;
    const double poured_g = 5.0 * (i * 0.012);
    const int32_t raw = vessel_raw + static_cast<int32_t>(poured_g * 435.0);
    s = engine.process_sample(raw, t, 4050, false);
  }
  check(s.state == brewflow::BrewState::POURING,
        "FSM: auto-detects pour start and transitions ARMED -> POURING");
  check(s.timer_ms >= 4200 && s.timer_ms <= 5200,
        "FSM: backdates brew timer close to first drop",
        "timer_ms=" + std::to_string(s.timer_ms));
  check(s.display_weight_g >= 23.0 && s.display_weight_g <= 25.5,
        "FSM: tracks bloom weight accurately",
        "weight=" + std::to_string(s.display_weight_g));

  // Continue pouring up to 240g
  for (int i = 0; i < 400; ++i) {
    t += 12;
    const double poured_g = 24.0 + (216.0 * i / 399.0);
    const int32_t raw = vessel_raw + static_cast<int32_t>(poured_g * 435.0);
    s = engine.process_sample(raw, t, 4050, false);
  }
  check(std::fabs(s.display_weight_g - 240.0) <= 2.0,
        "FSM: tracks 240g total brew weight");

  // Lift server off scale (weight drops sharply below 10g) -> auto-FINISH preserving peak weight
  for (int i = 0; i < 40; ++i) {
    t += 12;
    s = engine.process_sample(cal.zero_offset, t, 4050, false);
  }
  check(s.state == brewflow::BrewState::FINISHED,
        "FSM: auto-stops on server lift-off (POURING -> FINISHED)");
  check(engine.final_weight_g() >= 235.0,
        "FSM: preserves final brew weight on lift-off",
        "final=" + std::to_string(engine.final_weight_g()));

  // Overload detection test (>1000g gross)
  engine.reset_timer();
  const int32_t overload_raw = cal.zero_offset + static_cast<int32_t>(1050.0 * 435.0);
  s = engine.process_sample(overload_raw, t + 12, 4050, false);
  check(s.overload, "BrewScaleEngine: flags overload when gross load >= 1000g");
}

void test_ble_gatt_and_ws_protocols() {
  brewflow::TelemetrySample in{};
  in.ts_ms = 134000;
  in.raw_weight_g = 285.24;
  in.display_weight_g = 285.2;
  in.flow_rate_gps = 4.8;
  in.timer_ms = 134000;
  in.state = brewflow::BrewState::POURING;
  in.battery_pct = 86;
  in.battery_mv = 4030;
  in.charging = false;
  in.stable = true;
  in.overload = false;

  auto frame = brewflow::encode_ble_telemetry(in);
  brewflow::TelemetrySample decoded{};
  check(brewflow::decode_ble_telemetry(frame.data(), frame.size(), decoded),
        "BLE GATT: valid 20-byte frame decodes with checksum");
  check(std::fabs(decoded.display_weight_g - 285.2) < 0.01 &&
            std::fabs(decoded.flow_rate_gps - 4.8) < 0.01 &&
            decoded.timer_ms == 134000 &&
            decoded.state == brewflow::BrewState::POURING &&
            decoded.battery_pct == 86 && decoded.stable,
        "BLE GATT: round-trip fields match exactly");

  // Corrupt checksum -> must reject
  frame[19] ^= 0xFF;
  check(!brewflow::decode_ble_telemetry(frame.data(), frame.size(), decoded),
        "BLE GATT: corrupted checksum frame is rejected");

  // BLE Tare command (0x03 0x0F 0x00 0x00 0x00 0x00 XOR)
  uint8_t tare_cmd[7] = {0x03, 0x0F, 0x00, 0x00, 0x00, 0x00, 0x0C};
  check(brewflow::parse_ble_command(tare_cmd, sizeof(tare_cmd)) == brewflow::CommandAction::TARE,
        "BLE GATT: parses open-scale Tare command");

  // WebSocket JSON serialization + command parse
  char json[256]{};
  const size_t n = brewflow::format_ws_telemetry_json("brewflow-01", in, json, sizeof(json));
  check(n > 40 && std::strstr(json, "\"weightG\":285.2") != nullptr &&
            std::strstr(json, "\"flowRateGps\":4.8") != nullptr &&
            std::strstr(json, "\"state\":\"pouring\"") != nullptr,
        "WS Protocol: formats telemetry JSON matching server contract", json);
  check(brewflow::parse_ws_command_json("{\"type\":\"command\",\"action\":\"tare\"}") ==
            brewflow::CommandAction::TARE,
        "WS Protocol: parses tare command JSON");
  check(brewflow::parse_ws_command_json("{\"type\":\"command\",\"action\":\"timer_toggle\"}") ==
            brewflow::CommandAction::TIMER_TOGGLE,
        "WS Protocol: parses timer_toggle command JSON");
}

void test_battery_monitor() {
  brewflow::BatteryMonitor bm(0.5);
  check(brewflow::BatteryMonitor::voltage_to_soc_pct(4200) == 100, "Battery: 4.20V -> 100%");
  check(brewflow::BatteryMonitor::voltage_to_soc_pct(3800) == 50, "Battery: 3.80V -> 50%");
  check(brewflow::BatteryMonitor::voltage_to_soc_pct(3300) == 0, "Battery: 3.30V -> 0%");

  bm.update_from_adc_mv(1800, 2.0);  // 3600mV -> ~13% low battery
  check(bm.battery_mv() == 3600 && bm.is_low(), "Battery: flags low battery <= 15%");
}

}  // namespace

int main() {
  std::cout << "=== BrewFlow Firmware Core Unit Tests ===\n";
  test_median_kalman_01g_and_spike_rejection();
  test_flow_rate_differentiation();
  test_tare_calibration_and_auto_pour_fsm();
  test_ble_gatt_and_ws_protocols();
  test_battery_monitor();

  std::cout << "\nSummary: " << g_passed << " passed, " << g_failed << " failed.\n";
  return g_failed == 0 ? 0 : 1;
}
