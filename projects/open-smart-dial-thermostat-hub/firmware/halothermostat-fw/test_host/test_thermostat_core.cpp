#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <string>

#include "dock_protocol.hpp"
#include "hvac_controller.hpp"
#include "rotary_input.hpp"
#include "schedule_engine.hpp"
#include "sensor_fusion.hpp"

namespace {

int g_passed = 0;
int g_failed = 0;

#define EXPECT_TRUE(cond)                                                              \
  do {                                                                                 \
    if (!(cond)) {                                                                     \
      std::cerr << "[FAIL] " << __func__ << ":" << __LINE__ << " -> " #cond << "\n";  \
      ++g_failed;                                                                      \
      return;                                                                          \
    }                                                                                  \
  } while (0)

#define EXPECT_NEAR(a, b, eps) EXPECT_TRUE(std::fabs((a) - (b)) <= (eps))

void test_compressor_5min_short_cycle_guard() {
  halo::HvacConfig cfg;
  cfg.hysteresis_c = 0.4f;
  cfg.min_compressor_off_s = 300;
  cfg.min_compressor_on_s = 180;
  cfg.fan_post_purge_s = 60;

  halo::HvacController ctrl(cfg);
  ctrl.set_mode(halo::HvacMode::COOL, 0);
  ctrl.set_targets(20.0f, 24.0f);

  // Room is hot (25.0C >= 24.4C) -> compressor starts immediately (first cycle)
  auto s = ctrl.update(25.0f, 10);
  EXPECT_TRUE(s.relays.y_cool);
  EXPECT_TRUE(s.relays.g_fan);
  EXPECT_TRUE(!s.relays.w_heat);
  EXPECT_TRUE(s.action == halo::HvacAction::COOLING);

  // Room cools quickly to 23.0C at t=60s -> min ON time (180s) must keep compressor running
  s = ctrl.update(23.0f, 60);
  EXPECT_TRUE(s.relays.y_cool);

  // At t=195s (on_time = 185s >= 180s) and room <= 23.6C -> compressor turns off, fan post-purge begins
  s = ctrl.update(23.4f, 195);
  EXPECT_TRUE(!s.relays.y_cool);
  EXPECT_TRUE(s.relays.g_fan);
  EXPECT_TRUE(s.action == halo::HvacAction::FAN);

  // At t=260s (>60s purge), fan turns off
  s = ctrl.update(23.8f, 260);
  EXPECT_TRUE(!s.relays.y_cool);
  EXPECT_TRUE(!s.relays.g_fan);
  EXPECT_TRUE(s.action == halo::HvacAction::IDLE);

  // Room spikes to 26.0C at t=300s (only 105s since compressor turned off at t=195s)
  // MUST be blocked by 5-minute (300s) short-cycle guard!
  s = ctrl.update(26.0f, 300);
  EXPECT_TRUE(!s.relays.y_cool);
  EXPECT_TRUE(s.action == halo::HvacAction::LOCKED_OUT);
  EXPECT_TRUE(s.lockout_remaining_s == 195);

  // Still locked at t=494s (299s off)
  s = ctrl.update(26.0f, 494);
  EXPECT_TRUE(!s.relays.y_cool);
  EXPECT_TRUE(s.lockout_remaining_s == 1);

  // Unlocked at t=495s (300s off) -> compressor allowed to restart
  s = ctrl.update(26.0f, 495);
  EXPECT_TRUE(s.relays.y_cool);
  EXPECT_TRUE(s.action == halo::HvacAction::COOLING);
  EXPECT_TRUE(s.lockout_remaining_s == 0);
  ++g_passed;
}

void test_heat_hysteresis_and_mutual_interlock() {
  halo::HvacController ctrl;
  ctrl.set_mode(halo::HvacMode::AUTO, 0);
  ctrl.set_targets(21.0f, 24.0f);

  // Cold room -> Heating starts
  auto s = ctrl.update(20.0f, 10);
  EXPECT_TRUE(s.relays.w_heat);
  EXPECT_TRUE(!s.relays.y_cool);
  EXPECT_TRUE(s.action == halo::HvacAction::HEATING);

  // Inside hysteresis band (21.2C < 21.4C) -> stays heating
  s = ctrl.update(21.2f, 150);
  EXPECT_TRUE(s.relays.w_heat);
  EXPECT_TRUE(!s.relays.y_cool);

  // Above 21.4C after min_heat_on_s -> stops heating
  s = ctrl.update(21.5f, 200);
  EXPECT_TRUE(!s.relays.w_heat);
  EXPECT_TRUE(!s.relays.y_cool);

  // Sudden heat spike to 25.5C -> transitions cleanly to cooling without ever having W & Y simultaneously on
  s = ctrl.update(25.5f, 210);
  EXPECT_TRUE(!s.relays.w_heat);
  EXPECT_TRUE(s.relays.y_cool);
  EXPECT_TRUE(s.action == halo::HvacAction::COOLING);

  // OFF mode cuts everything immediately
  ctrl.set_mode(halo::HvacMode::OFF, 220);
  s = ctrl.update(25.5f, 221);
  EXPECT_TRUE(!s.relays.w_heat && !s.relays.y_cool && !s.relays.g_fan);
  EXPECT_TRUE(s.action == halo::HvacAction::IDLE);
  ++g_passed;
}

void test_seven_day_schedule_and_eco_away() {
  halo::ScheduleEngine sched;

  // Monday 07:00 (420 min) -> Wake 21.5 / 24.5
  auto r = sched.evaluate(0, 420, 1000);
  EXPECT_NEAR(r.heat_c, 21.5f, 0.01f);
  EXPECT_TRUE(!r.eco_active);

  // Monday 10:00 (600 min) -> Away Eco 18.0 / 26.5
  r = sched.evaluate(0, 600, 2000);
  EXPECT_NEAR(r.heat_c, 18.0f, 0.01f);
  EXPECT_TRUE(r.eco_active);

  // Monday 02:00 (120 min, before first block 06:30) -> wraps to Sunday Sleep (19.0 / 25.0)
  r = sched.evaluate(0, 120, 3000);
  EXPECT_NEAR(r.heat_c, 19.0f, 0.01f);
  EXPECT_TRUE(r.eco_active);

  // Temporary hold overrides until expiry
  sched.set_temporary_hold(23.0f, 25.0f, 5000);
  r = sched.evaluate(0, 600, 4000);
  EXPECT_NEAR(r.heat_c, 23.0f, 0.01f);
  EXPECT_TRUE(r.active_preset == halo::PresetMode::HOLD);

  // After hold expires -> returns to scheduled block
  r = sched.evaluate(0, 600, 5001);
  EXPECT_NEAR(r.heat_c, 18.0f, 0.01f);
  EXPECT_TRUE(r.active_preset == halo::PresetMode::SCHEDULE);

  // Away Eco forces Eco bounds regardless of time
  sched.set_eco_bounds(17.0f, 27.0f);
  sched.set_away_eco(true);
  r = sched.evaluate(2, 1100, 6000);
  EXPECT_NEAR(r.heat_c, 17.0f, 0.01f);
  EXPECT_NEAR(r.cool_c, 27.0f, 0.01f);
  EXPECT_TRUE(r.active_preset == halo::PresetMode::ECO_AWAY);
  ++g_passed;
}

void test_sht41_thermal_comp_and_multiroom_fusion() {
  halo::SensorFusion fusion;
  fusion.set_thermal_compensation(0.8f, 0.4f);
  fusion.set_probe_timeout_s(300);

  // Backlight 50% (0.4C bias) + Radio 50% (0.2C bias) -> local raw 22.0C becomes 21.4C
  const float comp = fusion.compensate_local_sht41(22.0f, 0.5f, 0.5f);
  EXPECT_NEAR(comp, 21.4f, 0.001f);

  // Add occupied bedroom probe (19.4C, weight 1.0 * 1.5 occupancy boost = 1.5)
  halo::RoomProbeReading bedroom{1, 19.4f, 50.0f, 1.0f, true, true, 900};
  EXPECT_TRUE(fusion.upsert_remote_probe(bedroom));

  // Add stale garage probe (last_seen 100s, now 1000s -> age 900s > 300s -> MUST be ignored)
  halo::RoomProbeReading stale_garage{2, 5.0f, 80.0f, 2.0f, false, true, 100};
  EXPECT_TRUE(fusion.upsert_remote_probe(stale_garage));

  auto env = fusion.compute(22.0f, 44.0f, 1.0f, 0.5f, 0.5f, 1000);
  // Expected weighted avg: (21.4 * 1.0 + 19.4 * 1.5) / 2.5 = 50.5 / 2.5 = 20.2C
  EXPECT_NEAR(env.local_compensated_temp_c, 21.4f, 0.001f);
  EXPECT_NEAR(env.fused_temp_c, 20.2f, 0.01f);
  EXPECT_TRUE(env.active_probe_count == 2);
  ++g_passed;
}

void test_rotary_as5600_wraparound_and_hall_quadrature() {
  halo::RotaryInput rot(4, 0.5f);

  // AS5600 wrap-around forward across 4095 -> 0 (+100 counts -> +1 detent -> +0.5C)
  EXPECT_NEAR(rot.feed_as5600_raw(4050), 0.0f, 0.001f);
  EXPECT_NEAR(rot.feed_as5600_raw(54), 0.5f, 0.001f);

  // AS5600 wrap-around backward across 0 -> 4095 (-100 counts -> -1 detent -> -0.5C)
  EXPECT_NEAR(rot.feed_as5600_raw(4050), -0.5f, 0.001f);

  // Quadrature Hall 4 transitions CW: 00 -> 10 -> 11 -> 01 -> 00 => +4 counts => +0.5C
  halo::RotaryInput hall(4, 0.5f);
  EXPECT_NEAR(hall.feed_hall_quadrature(false, false), 0.0f, 0.001f);
  EXPECT_NEAR(hall.feed_hall_quadrature(true, false), 0.0f, 0.001f);
  EXPECT_NEAR(hall.feed_hall_quadrature(true, true), 0.0f, 0.001f);
  EXPECT_NEAR(hall.feed_hall_quadrature(false, true), 0.0f, 0.001f);
  EXPECT_NEAR(hall.feed_hall_quadrature(false, false), 0.5f, 0.001f);

  // VCNL4040 proximity wake & sleep timeout
  halo::ProximityWake wake(80, 20);
  EXPECT_NEAR(wake.update(120, false, 100), 0.90f, 0.001f);
  EXPECT_TRUE(wake.is_awake());
  EXPECT_NEAR(wake.update(10, false, 125), 0.08f, 0.001f);
  EXPECT_TRUE(!wake.is_awake());
  ++g_passed;
}

void test_rs485_dock_crc_and_ha_mqtt_discovery() {
  halo::DockCommandFrame tx{};
  tx.seq = 42;
  tx.relays.w_heat = true;
  tx.relays.g_fan = true;
  tx.flags = 0x02;

  auto wire = halo::encode_dock_frame(tx);
  halo::DockCommandFrame rx{};
  EXPECT_TRUE(halo::decode_dock_frame(wire.data(), wire.size(), rx));
  EXPECT_TRUE(rx.seq == 42);
  EXPECT_TRUE(rx.relays == tx.relays);

  // Corrupt 1 bit -> CRC MUST reject
  wire[3] ^= 0x04;
  EXPECT_TRUE(!halo::decode_dock_frame(wire.data(), wire.size(), rx));

  // Illegal W+Y simultaneous mask -> encoder MUST sanitize both OFF
  halo::DockCommandFrame bad{};
  bad.relays.w_heat = true;
  bad.relays.y_cool = true;
  auto sanitized = halo::encode_dock_frame(bad);
  EXPECT_TRUE(halo::decode_dock_frame(sanitized.data(), sanitized.size(), rx));
  EXPECT_TRUE(!rx.relays.w_heat && !rx.relays.y_cool);

  // Home Assistant MQTT Discovery & State JSON smoke checks
  const std::string disc =
      halo::build_ha_discovery_json("01", "HaloThermostat", "halothermostat/main");
  EXPECT_TRUE(disc.find("\"unique_id\":\"halothermostat_01\"") != std::string::npos);
  EXPECT_TRUE(disc.find("\"preset_modes\":[\"none\",\"home\",\"eco\"]") != std::string::npos);

  halo::HvacStatus st{};
  st.mode = halo::HvacMode::HEAT;
  st.action = halo::HvacAction::HEATING;
  st.relays.w_heat = true;
  st.relays.g_fan = true;
  const std::string state = halo::build_ha_state_json(21.25f, 46.5f, 22.5f, st, halo::PresetMode::HOLD);
  EXPECT_TRUE(state.find("\"action\":\"heating\"") != std::string::npos);
  EXPECT_TRUE(state.find("\"w\":true") != std::string::npos);
  ++g_passed;
}

}  // namespace

int main() {
  test_compressor_5min_short_cycle_guard();
  test_heat_hysteresis_and_mutual_interlock();
  test_seven_day_schedule_and_eco_away();
  test_sht41_thermal_comp_and_multiroom_fusion();
  test_rotary_as5600_wraparound_and_hall_quadrature();
  test_rs485_dock_crc_and_ha_mqtt_discovery();

  std::cout << "HaloThermostat Firmware Core Tests: " << g_passed << " passed, "
            << g_failed << " failed.\n";
  return g_failed == 0 ? 0 : 1;
}
