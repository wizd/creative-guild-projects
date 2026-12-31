#include <cmath>
#include <cstdint>
#include <iostream>
#include <string>
#include <vector>

#include "circadian_led.hpp"
#include "mmwave_parser.hpp"
#include "sleep_engine.hpp"
#include "touch_ctrl.hpp"

using namespace sleephalo;

namespace {

int g_passed = 0;
int g_failed = 0;

#define EXPECT_TRUE(cond, msg)                                                      \
  do {                                                                              \
    if (cond) {                                                                     \
      ++g_passed;                                                                   \
    } else {                                                                        \
      ++g_failed;                                                                   \
      std::cerr << "[FAIL] " << __func__ << ":" << __LINE__ << " -> " << (msg) << "\n"; \
    }                                                                               \
  } while (0)

std::vector<uint8_t> build_ld2410b_frame(uint8_t state, uint16_t move_cm, uint8_t move_e,
                                         uint16_t stat_cm, uint8_t stat_e, uint16_t det_cm) {
  // Payload = 13 bytes: type(0x02), 0xAA, state, move_dist(2), move_e(1), stat_dist(2), stat_e(1), det_dist(2), 0x55, 0x00
  std::vector<uint8_t> f = {
      0xF4, 0xF3, 0xF2, 0xF1,
      13, 0,
      0x02, 0xAA, state,
      static_cast<uint8_t>(move_cm & 0xFF), static_cast<uint8_t>(move_cm >> 8), move_e,
      static_cast<uint8_t>(stat_cm & 0xFF), static_cast<uint8_t>(stat_cm >> 8), stat_e,
      static_cast<uint8_t>(det_cm & 0xFF), static_cast<uint8_t>(det_cm >> 8),
      0x55, 0x00,
      0xF8, 0xF7, 0xF6, 0xF5,
  };
  return f;
}

std::vector<uint8_t> build_mr60bha1_frame(uint8_t ctrl, uint8_t cmd, const std::vector<uint8_t>& payload) {
  std::vector<uint8_t> f = {
      0x53, 0x59, ctrl, cmd,
      static_cast<uint8_t>((payload.size() >> 8) & 0xFF),
      static_cast<uint8_t>(payload.size() & 0xFF),
  };
  f.insert(f.end(), payload.begin(), payload.end());
  uint32_t sum = 0;
  for (uint8_t b : f) sum += b;
  f.push_back(static_cast<uint8_t>(sum & 0xFF));
  f.push_back(0x54);
  f.push_back(0x43);
  return f;
}

void test_ld2410b_parser_streaming_and_corruption() {
  Ld2410bParser parser;
  std::vector<RadarFrame> out;

  // Leading garbage + split frame + coalesced second frame
  auto f1 = build_ld2410b_frame(0x03, 95, 62, 92, 85, 92);
  auto f2 = build_ld2410b_frame(0x02, 0, 0, 110, 74, 110);
  std::vector<uint8_t> stream = {0x99, 0x11, 0xF4, 0x00};
  stream.insert(stream.end(), f1.begin(), f1.end());
  stream.insert(stream.end(), f2.begin(), f2.end());

  // Feed 1 byte at a time to stress fragment assembly
  for (size_t i = 0; i < stream.size(); ++i) {
    parser.feed(&stream[i], 1, static_cast<uint32_t>(i * 10), out);
  }
  EXPECT_TRUE(out.size() == 2, "Should decode 2 coalesced LD2410B frames");
  EXPECT_TRUE(out[0].present && out[0].moving && out[0].stationary, "Frame 1 moving+stationary");
  EXPECT_TRUE(out[0].distance_cm == 92 && out[0].move_energy == 62, "Frame 1 distance & move energy");
  EXPECT_TRUE(!out[0].has_respiration && out[0].respiration_bpm == 0.0f, "24GHz must not fabricate respiration BPM");
  EXPECT_TRUE(out[1].present && !out[1].moving && out[1].stationary, "Frame 2 stationary only");

  // Bad tail frame increments bad_frames
  auto bad = build_ld2410b_frame(0x02, 0, 0, 100, 50, 100);
  bad.back() = 0x00;
  size_t n = parser.feed(bad.data(), bad.size(), 999, out);
  EXPECT_TRUE(n == 0 && parser.bad_frames() >= 1, "Corrupted tail rejected");
}

void test_mr60bha1_parser_and_checksum() {
  Mr60bha1Parser parser;
  std::vector<RadarFrame> out;

  auto f_pres = build_mr60bha1_frame(0x80, 0x01, {0x01});
  auto f_dist = build_mr60bha1_frame(0x80, 0x04, {0x00, 0x6E});  // 110 cm
  auto f_resp = build_mr60bha1_frame(0x81, 0x02, {14});          // 14 BPM

  parser.feed(f_pres.data(), f_pres.size(), 100, out);
  parser.feed(f_dist.data(), f_dist.size(), 200, out);
  parser.feed(f_resp.data(), f_resp.size(), 300, out);

  EXPECT_TRUE(out.size() == 3, "Should decode 3 MR60BHA1 frames");
  EXPECT_TRUE(out.back().present && out.back().distance_cm == 110, "MR60BHA1 distance 110cm");
  EXPECT_TRUE(out.back().has_respiration && std::fabs(out.back().respiration_bpm - 14.0f) < 0.01f, "MR60BHA1 14 BPM");

  // Bad checksum rejected
  auto bad = build_mr60bha1_frame(0x81, 0x02, {16});
  bad[bad.size() - 3] ^= 0xFF;
  size_t n = parser.feed(bad.data(), bad.size(), 400, out);
  EXPECT_TRUE(n == 0 && parser.bad_frames() == 1, "MR60BHA1 bad checksum rejected");
}

void test_filters_remove_multipath_spikes() {
  MedianFilter5 mf;
  float last = 0.0f;
  // Normal quiet baseline ~5, with a single-sample multipath spike of 98
  const float samples[7] = {5.0f, 6.0f, 98.0f, 5.0f, 6.0f, 5.0f, 5.0f};
  for (float s : samples) last = mf.update(s);
  EXPECT_TRUE(last <= 6.5f, "5-point median filter must suppress isolated 98 spike");

  EmaFilter ema(0.25f);
  float v1 = ema.update(10.0f);
  float v2 = ema.update(50.0f);
  EXPECT_TRUE(std::fabs(v1 - 10.0f) < 0.01f && std::fabs(v2 - 20.0f) < 0.01f, "EMA low-pass step accuracy");
}

void test_breathing_478_cadence_and_zero_blue() {
  BreathingConfig cfg{};  // 4s inhale, 7s hold, 8s exhale, 15 min
  auto b_in_start = compute_breathing_frame(cfg, 0.1f);
  auto b_in_mid = compute_breathing_frame(cfg, 2.0f);
  auto b_hold = compute_breathing_frame(cfg, 6.0f);
  auto b_ex_mid = compute_breathing_frame(cfg, 15.0f);
  auto b_done = compute_breathing_frame(cfg, 15.0f * 60.0f + 1.0f);

  EXPECT_TRUE(b_in_start.phase == BreathPhase::INHALE, "0.1s is INHALE");
  EXPECT_TRUE(b_hold.phase == BreathPhase::HOLD, "6.0s is HOLD");
  EXPECT_TRUE(b_ex_mid.phase == BreathPhase::EXHALE, "15.0s is EXHALE");
  EXPECT_TRUE(b_done.phase == BreathPhase::COMPLETE && b_done.channels.amber_1800k == 0.0f, "Auto-off after 15m");
  EXPECT_TRUE(b_in_mid.channels.amber_1800k > b_in_start.channels.amber_1800k, "Brightness rises during inhale");
  EXPECT_TRUE(b_hold.channels.amber_1800k > b_ex_mid.channels.amber_1800k, "Brightness drops during exhale");
  EXPECT_TRUE(b_hold.channels.rgb_b == 0.0f && b_hold.channels.warm_4000k == 0.0f, "Zero blue & zero 4000K in 4-7-8");
}

void test_sunrise_monotonic_and_thermal_protection() {
  SunriseConfig scfg{};
  float prev_total = -1.0f;
  bool monotonic = true;
  for (int i = 0; i <= 30; ++i) {
    float p = static_cast<float>(i) / 30.0f;
    auto ch = compute_sunrise_frame(scfg, p);
    float total = ch.amber_1800k + ch.warm_4000k;
    if (total + 1e-4f < prev_total) monotonic = false;
    prev_total = total;
  }
  auto dawn = compute_sunrise_frame(scfg, 0.20f);
  auto noon = compute_sunrise_frame(scfg, 1.00f);
  EXPECT_TRUE(monotonic, "30-min sunrise total luminance must increase monotonically");
  EXPECT_TRUE(dawn.amber_1800k > dawn.warm_4000k, "Early sunrise is amber-dominant");
  EXPECT_TRUE(noon.warm_4000k > noon.amber_1800k, "Full sunrise transitions to 4000K daylight");

  // Power budget & NTC thermal safety checks
  LedChannels full{1.0f, 1.0f, 1.0f, 1.0f, 1.0f};
  auto cool = apply_thermal_and_power_budget(full, 35.0f);
  auto warm = apply_thermal_and_power_budget(full, 60.0f);
  auto hot = apply_thermal_and_power_budget(full, 66.0f);
  EXPECT_TRUE(cool.estimated_ma <= 1150.1f && !cool.thermal_derated, "Power budget caps total LED current <=1150mA");
  EXPECT_TRUE(warm.thermal_derated && !warm.thermal_cutoff && warm.estimated_ma < cool.estimated_ma, "Derates above 55C");
  EXPECT_TRUE(hot.thermal_cutoff && hot.pwm_amber == 0 && hot.pwm_warm == 0, "Hard thermal shutoff >=65C");

  // Ultra-dim nightlight strictly zero blue
  NightlightConfig ncfg{};
  auto nl = compute_nightlight_frame(ncfg, 2.0f, 1.0f);
  auto nl_pwm = apply_thermal_and_power_budget(nl, 28.0f);
  EXPECT_TRUE(nl.rgb_b == 0.0f && nl.warm_4000k == 0.0f && nl_pwm.pwm_amber >= 1 && nl_pwm.pwm_amber < 30,
              "Nightlight outputs ultra-dim 1800K amber only");
}

void test_touch_controller_gestures() {
  TouchController tc;
  float br = 0.50f;
  // Single tap
  tc.update(true, 100, br);
  tc.update(true, 140, br);   // debounced pressed
  tc.update(false, 220, br);
  tc.update(false, 260, br);  // debounced released
  TouchEvent ev = tc.update(false, 650, br);
  EXPECT_TRUE(ev == TouchEvent::SINGLE_TAP, "Single tap recognized after double-tap window");

  // Double tap
  tc.update(true, 1000, br);
  tc.update(true, 1040, br);
  tc.update(false, 1100, br);
  tc.update(false, 1140, br);
  tc.update(true, 1220, br);
  tc.update(true, 1260, br);
  tc.update(false, 1320, br);
  TouchEvent ev2 = tc.update(false, 1360, br);
  EXPECT_TRUE(ev2 == TouchEvent::DOUBLE_TAP, "Double tap toggles 4-7-8 breathing");

  // Long hold smooth dimming
  float before = br;
  tc.update(true, 2000, br);
  tc.update(true, 2040, br);
  tc.update(true, 2600, br);
  TouchEvent ev3 = tc.update(true, 2850, br);
  EXPECT_TRUE(ev3 == TouchEvent::LONG_HOLD_DIM && br > before, "Long press smoothly brightens");
  tc.update(false, 2900, br);
  TouchEvent ev4 = tc.update(false, 2940, br);
  EXPECT_TRUE(ev4 == TouchEvent::LONG_HOLD_END, "Long press release flips next dim direction");
}

void test_sleep_engine_full_night_and_nightlight_hysteresis() {
  SleepEngine engine;
  engine.reset("2026-12-30");

  auto make_frame = [](bool present, bool moving, uint8_t move_e, uint8_t stat_e) {
    RadarFrame f{};
    f.present = present;
    f.moving = moving;
    f.stationary = present && !moving;
    f.distance_cm = present ? 95 : 0;
    f.move_energy = move_e;
    f.stationary_energy = stat_e;
    return f;
  };

  // 1) 23:00..23:20 settling in bed -> falls asleep
  for (int sec = 0; sec < 20 * 60; ++sec) {
    uint16_t mod = static_cast<uint16_t>((23 * 60 + sec / 60) % 1440);
    bool quiet = sec >= 5 * 60;
    engine.step_1hz(make_frame(true, !quiet, quiet ? 3 : 22, 65), mod);
  }
  EXPECT_TRUE(engine.live().in_bed && engine.live().stage == SleepStage::LIGHT_SLEEP, "In-bed quiet transitions to light sleep");

  // 2) Brief 4-second dropout must NOT false-trigger nightlight (threshold is 8s)
  for (int s = 0; s < 4; ++s) {
    engine.step_1hz(make_frame(false, false, 0, 0), 23 * 60 + 21);
  }
  EXPECT_TRUE(!engine.live().nightlight_requested && engine.live().night_exit_count == 0,
              "4s radar dropout must not false-trigger nightlight");

  // 3) Deep sleep + toss event at 01:00
  for (int sec = 0; sec < 30 * 60; ++sec) {
    uint16_t mod = static_cast<uint16_t>((23 * 60 + 22 + sec / 60) % 1440);
    engine.step_1hz(make_frame(true, false, 2, 70), mod);
  }
  EXPECT_TRUE(engine.live().stage == SleepStage::DEEP_SLEEP, "Continuous quiet reaches DEEP_SLEEP");

  // Simulate realistic 6s toss-and-turn
  for (int s = 0; s < 6; ++s) {
    engine.step_1hz(make_frame(true, true, 78, 50), 60);
  }
  EXPECT_TRUE(engine.live().toss_count == 1, "Toss-and-turn detected cleanly");

  // 4) Nocturnal bathroom exit at 02:30 (20s absent -> triggers footlight)
  for (int s = 0; s < 20; ++s) {
    engine.step_1hz(make_frame(false, false, 0, 0), 150);
  }
  EXPECT_TRUE(engine.live().stage == SleepStage::OUT_OF_BED_NIGHT && engine.live().nightlight_requested,
              "Nocturnal bed exit triggers ultra-dim footlight");
  EXPECT_TRUE(engine.live().night_exit_count == 1, "Night exit count incremented to 1");

  // 5) Return to bed -> stays lit for 45s fade window then turns off
  for (int s = 0; s < 20; ++s) {
    engine.step_1hz(make_frame(true, false, 8, 60), 154);
  }
  EXPECT_TRUE(engine.live().in_bed && engine.live().nightlight_requested, "Footlight stays gently lit during return fade");
  for (int s = 0; s < 40; ++s) {
    engine.step_1hz(make_frame(true, false, 3, 68), 155);
  }
  EXPECT_TRUE(!engine.live().nightlight_requested, "Footlight turns off cleanly after 45s fade");

  std::string json = engine.export_last_night_json(RadarType::LD2410B_24GHZ);
  EXPECT_TRUE(json.find("\"cloud_uploads\": 0") != std::string::npos, "JSON asserts 0 cloud uploads");
  EXPECT_TRUE(json.find("\"has_camera\": false") != std::string::npos, "JSON asserts no camera");
}

}  // namespace

int main() {
  test_ld2410b_parser_streaming_and_corruption();
  test_mr60bha1_parser_and_checksum();
  test_filters_remove_multipath_spikes();
  test_breathing_478_cadence_and_zero_blue();
  test_sunrise_monotonic_and_thermal_protection();
  test_touch_controller_gestures();
  test_sleep_engine_full_night_and_nightlight_hysteresis();

  std::cout << "SleepHalo C++17 Firmware Tests: " << g_passed << " passed, " << g_failed << " failed.\n";
  return g_failed == 0 ? 0 : 1;
}
