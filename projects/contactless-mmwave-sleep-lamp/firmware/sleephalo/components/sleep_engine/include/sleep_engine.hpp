#pragma once

#include <cstdint>
#include <string>
#include <vector>

#include "mmwave_parser.hpp"

namespace sleephalo {

enum class SleepStage : uint8_t {
  ABSENT = 0,
  OUT_OF_BED_NIGHT = 1,
  AWAKE_IN_BED = 2,
  FALLING_ASLEEP = 3,
  LIGHT_SLEEP = 4,
  DEEP_SLEEP = 5,
  RESTLESS = 6,
};

const char* sleep_stage_name(SleepStage s);

struct SleepConfig {
  uint16_t bed_min_cm = 20;
  uint16_t bed_max_cm = 220;
  uint16_t out_of_bed_confirm_sec = 8;    // Hysteresis before triggering nightlight
  uint16_t nightlight_return_fade_sec = 45;
  uint16_t night_window_start_min = 21 * 60 + 30;  // 21:30
  uint16_t night_window_end_min = 6 * 60 + 30;     // 06:30
  float toss_energy_threshold = 42.0f;
  uint16_t toss_cooldown_sec = 45;
};

struct MinuteSample {
  uint16_t minute_of_day = 0;  // 0..1439
  float activity = 0.0f;       // 0..100 filtered micro-motion activity index
  SleepStage stage = SleepStage::ABSENT;
  bool toss_event = false;
  bool nightlight_on = false;
  bool has_respiration = false;
  float respiration_bpm = 0.0f;
};

struct NightSummary {
  std::string date_iso = "2026-12-30";
  uint16_t bedtime_min = 0;
  uint16_t waketime_min = 0;
  uint16_t in_bed_minutes = 0;
  uint16_t calm_sleep_minutes = 0;
  uint16_t deep_calm_minutes = 0;
  uint16_t sleep_latency_minutes = 0;
  uint16_t toss_count = 0;
  uint16_t night_exit_count = 0;
  uint16_t nightlight_triggers = 0;
  float avg_activity = 0.0f;
  bool has_respiration = false;
  float avg_respiration_bpm = 0.0f;
};

struct SleepLiveState {
  SleepStage stage = SleepStage::ABSENT;
  bool in_bed = false;
  bool nightlight_requested = false;
  float filtered_activity = 0.0f;
  uint32_t quiet_streak_sec = 0;
  uint32_t absent_streak_sec = 0;
  uint32_t return_fade_remaining_sec = 0;
  uint16_t toss_count = 0;
  uint16_t night_exit_count = 0;
};

/** 5-point sliding median filter to eliminate single-frame mmWave multipath spikes. */
class MedianFilter5 {
 public:
  void reset();
  float update(float x);

 private:
  float ring_[5] = {0, 0, 0, 0, 0};
  uint8_t count_ = 0;
  uint8_t idx_ = 0;
};

/** First-order exponential moving average (low-pass) filter. */
class EmaFilter {
 public:
  explicit EmaFilter(float alpha = 0.25f) : alpha_(alpha) {}
  void reset();
  float update(float x);
  float value() const { return value_; }

 private:
  float alpha_;
  bool initialized_ = false;
  float value_ = 0.0f;
};

/**
 * 100% local-edge sleep & circadian presence engine.
 * Processes 1 Hz radar frames, performs denoising + hysteresis state transitions,
 * triggers ultra-dim nightlight on nocturnal bed exits, and aggregates minute-level timelines.
 */
class SleepEngine {
 public:
  explicit SleepEngine(const SleepConfig& cfg = SleepConfig{});
  void reset(const std::string& date_iso = "2026-12-30");
  void set_config(const SleepConfig& cfg) { cfg_ = cfg; }

  // Advance engine by 1 second given latest RadarFrame and local clock minute-of-day (0..1439).
  SleepLiveState step_1hz(const RadarFrame& frame, uint16_t minute_of_day);

  const SleepLiveState& live() const { return live_; }
  const std::vector<MinuteSample>& timeline() const { return timeline_; }
  NightSummary compute_summary() const;
  std::string export_last_night_json(RadarType radar_type) const;

  static bool is_night_window(uint16_t minute_of_day, uint16_t start_min, uint16_t end_min);

 private:
  SleepConfig cfg_;
  std::string date_iso_ = "2026-12-30";
  MedianFilter5 median_;
  EmaFilter ema_{0.22f};
  SleepLiveState live_{};

  bool has_entered_bed_tonight_ = false;
  bool has_fallen_asleep_ = false;
  uint32_t in_bed_total_sec_ = 0;
  uint32_t sleep_latency_sec_ = 0;
  uint32_t in_bed_confirm_sec_ = 0;
  uint32_t toss_cooldown_remaining_ = 0;

  // Per-minute accumulator
  int32_t cur_minute_ = -1;
  float min_act_sum_ = 0.0f;
  uint16_t min_sample_cnt_ = 0;
  bool min_toss_flag_ = false;
  bool min_nightlight_flag_ = false;
  float min_resp_sum_ = 0.0f;
  uint16_t min_resp_cnt_ = 0;
  SleepStage min_dominant_stage_ = SleepStage::ABSENT;

  std::vector<MinuteSample> timeline_;

  void flush_minute(uint16_t minute_of_day);
};

}  // namespace sleephalo
