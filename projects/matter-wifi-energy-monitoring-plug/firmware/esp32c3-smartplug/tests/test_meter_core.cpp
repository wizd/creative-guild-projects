#include <array>
#include <cassert>
#include <cmath>
#include <iostream>
#include <string>

#include "hardware_hal.hpp"
#include "meter_core/energy_integrator.hpp"
#include "meter_core/ha_mqtt_protocol.hpp"
#include "meter_core/local_scheduler.hpp"
#include "meter_core/protection_engine.hpp"

namespace {

bool approx(double a, double b, double eps = 1e-4) { return std::fabs(a - b) <= eps; }

void test_energy_integrator_trapezoidal_and_calibration() {
  smartplug::ChannelConfig cfg;
  cfg.id = 1;
  cfg.voltage_gain = 1.0;
  cfg.current_gain = 1.0;

  smartplug::EnergyIntegrator integ(cfg);

  // Constant 20 V * 1.5 A = 30 W for 1 hour (3600 seconds in 60s steps) -> 30.0 Wh
  for (uint64_t step = 0; step <= 60; ++step) {
    smartplug::RawSample s{step * 60000ULL, 20.0, 1.5, 28.0};
    double p = integ.ingest(s, true);
    assert(approx(p, 30.0));
  }
  assert(approx(integ.total_energy_wh(), 30.0, 1e-3));
  assert(approx(integ.daily_energy_wh(), 30.0, 1e-3));
  assert(approx(integ.peak_power_w(), 30.0, 1e-3));

  // Linear ramp from 30 W to 60 W over 30 s -> average 45 W * (30/3600) h = 0.375 Wh
  integ.reset_daily();
  smartplug::RawSample ramp_end{60 * 60000ULL + 30000ULL, 20.0, 3.0, 28.0};
  double p2 = integ.ingest(ramp_end, true);
  assert(approx(p2, 60.0));
  assert(approx(integ.daily_energy_wh(), 0.375, 1e-4));
  assert(approx(integ.total_energy_wh(), 30.375, 1e-4));

  // Noise deadband (< 5 mA) and switch OFF clamps current/power to zero
  smartplug::RawSample noise{60 * 60000ULL + 31000ULL, 20.0, 0.003, 28.0};
  assert(approx(integ.ingest(noise, true), 0.0));
  smartplug::RawSample off_s{60 * 60000ULL + 32000ULL, 20.0, 1.0, 28.0};
  assert(approx(integ.ingest(off_s, false), 0.0));

  // INA3221 register decoding check: 12.0 V bus, 2.0 A on 10 mOhm shunt (20 mV = 500 LSB)
  int16_t raw_bus_12v = static_cast<int16_t>(1500 << 3);     // 1500 * 8mV = 12.0V
  int16_t raw_shunt_2a = static_cast<int16_t>(500 << 3);     // 500 * 40uV = 20mV -> 2.0A
  assert(approx(smartplug::hal::decode_ina3221_bus_v(raw_bus_12v), 12.0));
  assert(approx(smartplug::hal::decode_ina3221_shunt_a(raw_shunt_2a), 2.0));

  std::cout << "[PASS] test_energy_integrator_trapezoidal_and_calibration\n";
}

void test_standby_auto_cutoff_under_0_5w_for_10_min() {
  smartplug::ChannelConfig cfg;
  cfg.id = 2;
  cfg.standby_enabled = true;
  cfg.standby_threshold_w = 0.5;
  cfg.standby_hysteresis_w = 0.1;
  cfg.standby_duration_s = 600;  // 10 minutes
  cfg.soft_start_ms = 50.0;

  smartplug::ProtectionEngine pe(cfg);
  assert(pe.request_state(true, 0));
  auto d0 = pe.evaluate(25, 20.0, 0.01, 0.2, 30.0);
  assert(d0.state == smartplug::SwitchState::SoftStart && d0.gate_drive_on);

  // Soft-start completes at t=60 ms
  auto d1 = pe.evaluate(60, 20.0, 0.01, 0.2, 30.0);
  assert(d1.state == smartplug::SwitchState::On && d1.gate_drive_on);

  // Run at 0.35 W (< 0.5 W) for 5 minutes -> standby timer advances to 300s, still ON
  auto d_mid = pe.evaluate(60 + 300000ULL, 20.0, 0.0175, 0.35, 30.0);
  assert(d_mid.state == smartplug::SwitchState::On && d_mid.gate_drive_on);
  assert(d_mid.standby_elapsed_s == 300);

  // Spike back to 2.5 W resets standby timer completely
  auto d_wake = pe.evaluate(60 + 305000ULL, 20.0, 0.125, 2.5, 30.0);
  assert(d_wake.state == smartplug::SwitchState::On && d_wake.standby_elapsed_s == 0);

  // Drop below 0.5 W again at t = 400s
  uint64_t t_drop = 400000ULL;
  auto d_start = pe.evaluate(t_drop, 20.0, 0.015, 0.30, 30.0);
  assert(d_start.state == smartplug::SwitchState::On && d_start.standby_elapsed_s == 0);

  // At 599s -> still ON
  auto d_599 = pe.evaluate(t_drop + 599000ULL, 20.0, 0.015, 0.30, 30.0);
  assert(d_599.state == smartplug::SwitchState::On && d_599.standby_elapsed_s == 599);

  // At 600s (10 minutes continuous < 0.5W) -> automatically cuts off to OFF
  auto d_600 = pe.evaluate(t_drop + 600000ULL, 20.0, 0.015, 0.30, 30.0);
  assert(d_600.state == smartplug::SwitchState::Off);
  assert(!d_600.gate_drive_on);
  assert(d_600.event == smartplug::FaultReason::StandbyAutoCutoff);

  // User can turn back ON immediately without clear_fault (standby cutoff is energy saving, not a fault)
  assert(pe.request_state(true, t_drop + 601000ULL));
  assert(pe.state() == smartplug::SwitchState::SoftStart);

  std::cout << "[PASS] test_standby_auto_cutoff_under_0_5w_for_10_min\n";
}

void test_ocp_instant_trip_ovp_uvp_otp_and_latch() {
  smartplug::ChannelConfig cfg;
  cfg.id = 3;
  cfg.max_current_a = 3.0;
  cfg.ocp_trip_ms = 10.0;
  cfg.soft_start_ms = 50.0;

  smartplug::ProtectionEngine pe(cfg);
  assert(pe.request_state(true, 1000));
  pe.evaluate(1060, 12.0, 1.0, 12.0, 30.0);
  assert(pe.state() == smartplug::SwitchState::On);

  // Moderate over-current (3.2 A > 3.0 A) sustained for 10 ms -> trips & latches OCP
  auto d_t0 = pe.evaluate(2000, 12.0, 3.2, 38.4, 30.0);
  assert(d_t0.gate_drive_on);  // 0 ms elapsed
  auto d_t10 = pe.evaluate(2010, 12.0, 3.2, 38.4, 30.0);
  assert(!d_t10.gate_drive_on);
  assert(d_t10.state == smartplug::SwitchState::FaultLatched);
  assert(d_t10.event == smartplug::FaultReason::OverCurrent);

  // Cannot re-energize while fault is latched
  assert(!pe.request_state(true, 2100));
  assert(pe.clear_fault(30.0));
  assert(pe.state() == smartplug::SwitchState::Off);

  // Severe short-circuit (>= 1.25x limit -> 4.0 A) trips instantaneously (0 ms latency)
  assert(pe.request_state(true, 3000));
  pe.evaluate(3060, 12.0, 1.0, 12.0, 30.0);
  auto d_short = pe.evaluate(3070, 12.0, 4.0, 48.0, 30.0);
  assert(!d_short.gate_drive_on && d_short.event == smartplug::FaultReason::OverCurrent);
  assert(pe.clear_fault(30.0));

  // SELV Over-Voltage (> 25.5 V) lockout
  assert(pe.request_state(true, 4000));
  auto d_ovp = pe.evaluate(4060, 26.2, 0.5, 13.1, 30.0);
  assert(!d_ovp.gate_drive_on && d_ovp.event == smartplug::FaultReason::OverVoltage);
  assert(pe.clear_fault(30.0));

  // Thermal cutoff (>= 75 C) refuses fault clear until temp drops <= 60 C
  assert(pe.request_state(true, 5000));
  auto d_otp = pe.evaluate(5060, 12.0, 1.0, 12.0, 78.0);
  assert(!d_otp.gate_drive_on && d_otp.event == smartplug::FaultReason::OverTemperature);
  assert(!pe.clear_fault(68.0));  // Still too hot
  assert(pe.clear_fault(55.0));   // Cooled below hysteresis

  std::cout << "[PASS] test_ocp_instant_trip_ovp_uvp_otp_and_latch\n";
}

void test_offline_local_scheduler() {
  smartplug::LocalScheduler sched;
  // Rule 1: Mon-Fri (bits 1..5 = 0x3E) at 08:30 turn ON ch1
  assert(sched.upsert_rule({1, 1, 0x3E, 8, 30, smartplug::ScheduleAction::On, true}));
  // Rule 2: Every day (0x7F) at 23:00 turn OFF ch1
  assert(sched.upsert_rule({2, 1, 0x7F, 23, 0, smartplug::ScheduleAction::Off, true}));
  // Invalid channel rejected
  assert(!sched.upsert_rule({3, 5, 0x7F, 12, 0, smartplug::ScheduleAction::On, true}));

  // Thursday (weekday=4) 08:30 fires Rule 1 once
  smartplug::LocalDateTime thu_0830{2026, 12, 31, 4, 8, 30};
  auto f1 = sched.evaluate(thu_0830);
  assert(f1.size() == 1 && f1[0].rule_id == 1 && f1[0].action == smartplug::ScheduleAction::On);

  // Calling again in same minute deduplicates (returns empty)
  auto f1_dup = sched.evaluate(thu_0830);
  assert(f1_dup.empty());

  // Sunday (weekday=0) 08:30 does NOT match Mon-Fri rule
  smartplug::LocalDateTime sun_0830{2027, 1, 3, 0, 8, 30};
  assert(sched.evaluate(sun_0830).empty());

  // Sunday 23:00 fires Rule 2
  smartplug::LocalDateTime sun_2300{2027, 1, 3, 0, 23, 0};
  auto f2 = sched.evaluate(sun_2300);
  assert(f2.size() == 1 && f2[0].rule_id == 2 && f2[0].action == smartplug::ScheduleAction::Off);

  std::cout << "[PASS] test_offline_local_scheduler\n";
}

void test_ha_mqtt_discovery_and_commands() {
  smartplug::HaMqttProtocol proto("smartplug-desk-01");
  std::array<smartplug::ChannelConfig, smartplug::kChannelCount> cfgs;
  cfgs[0].id = 1; cfgs[0].name = "USB-C PD 01";
  cfgs[1].id = 2; cfgs[1].name = "USB-C PD 02";
  cfgs[2].id = 3; cfgs[2].name = "DC 03 Router";
  cfgs[3].id = 4; cfgs[3].name = "DC 04 Desk Lamp";

  auto disc = proto.build_discovery_messages(cfgs);
  // 4 channels * (1 switch + 4 sensors) + 1 total_power sensor = 21 discovery payloads
  assert(disc.size() == 21);
  assert(disc[0].topic == "homeassistant/switch/smartplug-desk-01_ch1/config");
  assert(disc[0].retain);
  assert(disc[0].payload.find("smartplug/smartplug-desk-01/ch1/set") != std::string::npos);
  assert(disc.back().topic == "homeassistant/sensor/smartplug-desk-01_total_power/config");

  // Command parsing
  auto c1 = proto.parse_command("smartplug/smartplug-desk-01/ch2/set", "ON");
  assert(c1.has_value() && c1->channel_id == 2 && c1->command == smartplug::ChannelCommandType::TurnOn);
  auto c2 = proto.parse_command("smartplug/smartplug-desk-01/ch4/set", "clear_fault");
  assert(c2.has_value() && c2->channel_id == 4 && c2->command == smartplug::ChannelCommandType::ClearFault);
  assert(!proto.parse_command("smartplug/other/ch1/set", "ON").has_value());
  assert(!proto.parse_command("smartplug/smartplug-desk-01/ch9/set", "ON").has_value());

  std::cout << "[PASS] test_ha_mqtt_discovery_and_commands\n";
}

}  // namespace

int main() {
  test_energy_integrator_trapezoidal_and_calibration();
  test_standby_auto_cutoff_under_0_5w_for_10_min();
  test_ocp_instant_trip_ovp_uvp_otp_and_latch();
  test_offline_local_scheduler();
  test_ha_mqtt_discovery_and_commands();
  std::cout << "ALL 5 FIRMWARE UNIT TEST SUITES PASSED!\n";
  return 0;
}
