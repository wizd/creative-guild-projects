#include <algorithm>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <string>

#include "mmwave_parser.hpp"
#include "sleep_engine.hpp"

using namespace sleephalo;

/**
 * Simulates a realistic 8-hour bedroom sleep session (23:00 -> 07:00) through the exact
 * C++17 firmware SleepEngine pipeline and exports JSON for the local sleep dashboard.
 */
int main(int argc, char** argv) {
  std::string out_path = (argc > 1) ? argv[1] : "firmware_sim_night.json";

  SleepEngine engine;
  engine.reset("2026-12-30");

  // 22:50 to 07:10 = 500 minutes (30,000 seconds @ 1 Hz)
  constexpr int kStartMin = 22 * 60 + 50;
  constexpr int kTotalMins = 500;

  // Deterministic pseudo-noise helper (repeatable across runs)
  auto noise = [](int t) -> float {
    float v = std::sin(static_cast<float>(t) * 0.37f) * 2.1f + std::cos(static_cast<float>(t) * 0.13f) * 1.4f;
    return v;
  };

  for (int m = 0; m < kTotalMins; ++m) {
    uint16_t mod = static_cast<uint16_t>((kStartMin + m) % 1440);
    for (int s = 0; s < 60; ++s) {
      int t = m * 60 + s;
      RadarFrame f{};
      f.timestamp_ms = static_cast<uint32_t>(t * 1000);
      f.source = RadarType::LD2410B_24GHZ;
      f.has_respiration = false;

      if (m < 10 || m >= 490) {
        // Before bedtime (22:50-23:00) and after waking up (07:00-07:10)
        f.present = false;
      } else if (m >= 218 && m < 223) {
        // 02:28..02:33 nocturnal bathroom exit -> triggers ultra-dim footlight
        f.present = false;
      } else if (m < 24) {
        // 23:00..23:14 settling in bed with 4-7-8 breathing guidance
        f.present = true;
        f.distance_cm = 94;
        float act = std::max(4.0f, 32.0f - static_cast<float>(m - 10) * 1.8f + noise(t));
        f.moving = act > 18.0f;
        f.stationary = !f.moving;
        f.move_energy = static_cast<uint8_t>(std::clamp(act, 0.0f, 100.0f));
        f.stationary_energy = 72;
      } else {
        // Overnight cycles with realistic toss-and-turn bursts
        f.present = true;
        f.distance_cm = 96;
        bool toss_window = ((m == 78 || m == 152 || m == 284 || m == 368 || m == 435) && s >= 12 && s < 22);
        bool light_cycle = ((m % 95) > 62);
        if (toss_window) {
          f.moving = true;
          f.stationary = false;
          f.move_energy = static_cast<uint8_t>(68 + (s % 12));
          f.stationary_energy = 55;
        } else if (m >= 460) {
          // 06:30..07:00 sunrise alarm gradual awakening
          float wake_ramp = static_cast<float>(m - 460) / 30.0f;
          float act = std::clamp(8.0f + wake_ramp * 34.0f + noise(t), 2.0f, 65.0f);
          f.moving = act > 22.0f;
          f.stationary = !f.moving;
          f.move_energy = static_cast<uint8_t>(act);
          f.stationary_energy = 70;
        } else if (light_cycle) {
          float act = std::clamp(11.0f + std::fabs(noise(t)) * 2.5f, 4.0f, 24.0f);
          f.moving = false;
          f.stationary = true;
          f.move_energy = static_cast<uint8_t>(act);
          f.stationary_energy = 74;
        } else {
          // Deep calm sleep
          float act = std::clamp(3.2f + std::fabs(noise(t)) * 0.9f, 1.0f, 8.0f);
          f.moving = false;
          f.stationary = true;
          f.move_energy = static_cast<uint8_t>(act);
          f.stationary_energy = 78;
        }
      }
      engine.step_1hz(f, mod);
    }
  }

  std::string json = engine.export_last_night_json(RadarType::LD2410B_24GHZ);
  std::ofstream ofs(out_path);
  ofs << json;
  ofs.close();

  auto sum = engine.compute_summary();
  std::cout << "[OK] Simulated full night -> " << out_path
            << " (in_bed=" << sum.in_bed_minutes << "m, calm=" << sum.calm_sleep_minutes
            << "m, deep=" << sum.deep_calm_minutes << "m, tosses=" << sum.toss_count
            << ", night_exits=" << sum.night_exit_count << ")\n";
  return 0;
}
