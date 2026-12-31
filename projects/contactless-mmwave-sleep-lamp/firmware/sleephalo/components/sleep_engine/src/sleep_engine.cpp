#include "sleep_engine.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <iomanip>
#include <sstream>

namespace sleephalo {

const char* sleep_stage_name(SleepStage s) {
  switch (s) {
    case SleepStage::ABSENT: return "absent";
    case SleepStage::OUT_OF_BED_NIGHT: return "out_of_bed";
    case SleepStage::AWAKE_IN_BED: return "awake";
    case SleepStage::FALLING_ASLEEP: return "falling_asleep";
    case SleepStage::LIGHT_SLEEP: return "light";
    case SleepStage::DEEP_SLEEP: return "deep";
    case SleepStage::RESTLESS: return "restless";
  }
  return "absent";
}

void MedianFilter5::reset() {
  count_ = 0;
  idx_ = 0;
  for (float& v : ring_) v = 0.0f;
}

float MedianFilter5::update(float x) {
  ring_[idx_] = x;
  idx_ = static_cast<uint8_t>((idx_ + 1) % 5);
  if (count_ < 5) ++count_;
  std::array<float, 5> tmp{};
  for (uint8_t i = 0; i < count_; ++i) tmp[i] = ring_[i];
  for (uint8_t i = 1; i < count_; ++i) {
    float key = tmp[i];
    uint8_t j = i;
    while (j > 0 && tmp[j - 1] > key) {
      tmp[j] = tmp[j - 1];
      --j;
    }
    tmp[j] = key;
  }
  return tmp[count_ / 2];
}

void EmaFilter::reset() {
  initialized_ = false;
  value_ = 0.0f;
}

float EmaFilter::update(float x) {
  if (!initialized_) {
    value_ = x;
    initialized_ = true;
  } else {
    value_ = alpha_ * x + (1.0f - alpha_) * value_;
  }
  return value_;
}

SleepEngine::SleepEngine(const SleepConfig& cfg) : cfg_(cfg) {}

void SleepEngine::reset(const std::string& date_iso) {
  date_iso_ = date_iso;
  median_.reset();
  ema_.reset();
  live_ = SleepLiveState{};
  has_entered_bed_tonight_ = false;
  has_fallen_asleep_ = false;
  in_bed_total_sec_ = 0;
  sleep_latency_sec_ = 0;
  in_bed_confirm_sec_ = 0;
  toss_cooldown_remaining_ = 0;
  cur_minute_ = -1;
  min_act_sum_ = 0.0f;
  min_sample_cnt_ = 0;
  min_toss_flag_ = false;
  min_nightlight_flag_ = false;
  min_resp_sum_ = 0.0f;
  min_resp_cnt_ = 0;
  min_dominant_stage_ = SleepStage::ABSENT;
  timeline_.clear();
}

bool SleepEngine::is_night_window(uint16_t minute_of_day, uint16_t start_min, uint16_t end_min) {
  if (start_min <= end_min) {
    return minute_of_day >= start_min && minute_of_day <= end_min;
  }
  return minute_of_day >= start_min || minute_of_day <= end_min;
}

SleepLiveState SleepEngine::step_1hz(const RadarFrame& frame, uint16_t minute_of_day) {
  minute_of_day = static_cast<uint16_t>(minute_of_day % 1440);
  if (cur_minute_ >= 0 && cur_minute_ != static_cast<int32_t>(minute_of_day)) {
    flush_minute(static_cast<uint16_t>(cur_minute_));
  }
  cur_minute_ = static_cast<int32_t>(minute_of_day);

  bool valid_bed_target = frame.present &&
                          frame.distance_cm >= cfg_.bed_min_cm &&
                          frame.distance_cm <= cfg_.bed_max_cm;

  // Raw activity blends movement energy (dominant) with subtle stationary micro-motion
  float raw_activity = 0.0f;
  if (valid_bed_target) {
    raw_activity = frame.moving
                       ? std::clamp(static_cast<float>(frame.move_energy), 0.0f, 100.0f)
                       : std::clamp(static_cast<float>(frame.move_energy) * 0.65f +
                                        static_cast<float>(frame.stationary_energy) * 0.12f,
                                    0.0f, 100.0f);
  }

  float denoised = median_.update(raw_activity);
  float smoothed = ema_.update(denoised);
  live_.filtered_activity = smoothed;

  if (toss_cooldown_remaining_ > 0) --toss_cooldown_remaining_;

  bool night = is_night_window(minute_of_day, cfg_.night_window_start_min, cfg_.night_window_end_min);

  if (valid_bed_target) {
    live_.absent_streak_sec = 0;
    ++in_bed_confirm_sec_;
    if (in_bed_confirm_sec_ >= 5) {
      if (!live_.in_bed && live_.stage == SleepStage::OUT_OF_BED_NIGHT) {
        // Returned to bed from nocturnal exit -> start gentle 45s nightlight fade-out
        live_.return_fade_remaining_sec = cfg_.nightlight_return_fade_sec;
      }
      live_.in_bed = true;
      has_entered_bed_tonight_ = true;
    }
  } else {
    in_bed_confirm_sec_ = 0;
    ++live_.absent_streak_sec;
    if (live_.absent_streak_sec >= cfg_.out_of_bed_confirm_sec) {
      if (live_.in_bed) {
        live_.in_bed = false;
        live_.quiet_streak_sec = 0;
        if (night && has_entered_bed_tonight_) {
          ++live_.night_exit_count;
          live_.stage = SleepStage::OUT_OF_BED_NIGHT;
          live_.nightlight_requested = true;
          live_.return_fade_remaining_sec = 0;
        } else {
          live_.stage = SleepStage::ABSENT;
          live_.nightlight_requested = false;
        }
      } else if (live_.stage == SleepStage::OUT_OF_BED_NIGHT && !night) {
        live_.stage = SleepStage::ABSENT;
        live_.nightlight_requested = false;
      }
    }
  }

  // Handle nightlight return fade-out countdown once back in bed
  if (live_.in_bed && live_.nightlight_requested) {
    if (live_.return_fade_remaining_sec > 0) {
      --live_.return_fade_remaining_sec;
      if (live_.return_fade_remaining_sec == 0) {
        live_.nightlight_requested = false;
      }
    } else {
      live_.nightlight_requested = false;
    }
  }

  // Classify sleep state while in bed
  if (live_.in_bed) {
    ++in_bed_total_sec_;
    if (denoised >= cfg_.toss_energy_threshold && toss_cooldown_remaining_ == 0) {
      ++live_.toss_count;
      min_toss_flag_ = true;
      toss_cooldown_remaining_ = cfg_.toss_cooldown_sec;
      live_.quiet_streak_sec = 0;
      live_.stage = SleepStage::RESTLESS;
    } else if (smoothed < 14.0f) {
      ++live_.quiet_streak_sec;
      if (!has_fallen_asleep_ && live_.quiet_streak_sec >= 600) {
        has_fallen_asleep_ = true;
        sleep_latency_sec_ = in_bed_total_sec_ > 600 ? (in_bed_total_sec_ - 600) : 0;
      }
      if (live_.quiet_streak_sec >= 1500) {
        live_.stage = SleepStage::DEEP_SLEEP;
      } else if (live_.quiet_streak_sec >= 600) {
        live_.stage = SleepStage::LIGHT_SLEEP;
      } else if (live_.quiet_streak_sec >= 180) {
        live_.stage = SleepStage::FALLING_ASLEEP;
      } else {
        live_.stage = SleepStage::AWAKE_IN_BED;
      }
    } else if (smoothed < 30.0f) {
      live_.quiet_streak_sec = live_.quiet_streak_sec > 30 ? (live_.quiet_streak_sec - 30) : 0;
      live_.stage = has_fallen_asleep_ ? SleepStage::LIGHT_SLEEP : SleepStage::AWAKE_IN_BED;
    } else {
      live_.quiet_streak_sec = 0;
      live_.stage = has_fallen_asleep_ ? SleepStage::RESTLESS : SleepStage::AWAKE_IN_BED;
    }
  }

  // Accumulate per-minute stats
  min_act_sum_ += live_.filtered_activity;
  ++min_sample_cnt_;
  if (live_.nightlight_requested) min_nightlight_flag_ = true;
  if (frame.has_respiration && frame.respiration_bpm > 0.0f) {
    min_resp_sum_ += frame.respiration_bpm;
    ++min_resp_cnt_;
  }
  min_dominant_stage_ = live_.stage;

  return live_;
}

void SleepEngine::flush_minute(uint16_t minute_of_day) {
  if (min_sample_cnt_ == 0) return;
  MinuteSample s{};
  s.minute_of_day = minute_of_day;
  s.activity = std::round((min_act_sum_ / static_cast<float>(min_sample_cnt_)) * 10.0f) / 10.0f;
  s.stage = min_dominant_stage_;
  s.toss_event = min_toss_flag_;
  s.nightlight_on = min_nightlight_flag_;
  if (min_resp_cnt_ > 0) {
    s.has_respiration = true;
    s.respiration_bpm = std::round((min_resp_sum_ / static_cast<float>(min_resp_cnt_)) * 10.0f) / 10.0f;
  }
  if (timeline_.size() >= 1440) {
    timeline_.erase(timeline_.begin());
  }
  timeline_.push_back(s);

  min_act_sum_ = 0.0f;
  min_sample_cnt_ = 0;
  min_toss_flag_ = false;
  min_nightlight_flag_ = false;
  min_resp_sum_ = 0.0f;
  min_resp_cnt_ = 0;
}

NightSummary SleepEngine::compute_summary() const {
  NightSummary sum{};
  sum.date_iso = date_iso_;
  sum.toss_count = live_.toss_count;
  sum.night_exit_count = live_.night_exit_count;
  sum.nightlight_triggers = live_.night_exit_count;
  sum.sleep_latency_minutes = static_cast<uint16_t>(sleep_latency_sec_ / 60);

  bool saw_bed = false;
  float act_total = 0.0f;
  uint16_t act_cnt = 0;
  float resp_total = 0.0f;
  uint16_t resp_cnt = 0;

  for (const auto& m : timeline_) {
    bool in_bed_stage = (m.stage != SleepStage::ABSENT && m.stage != SleepStage::OUT_OF_BED_NIGHT);
    if (in_bed_stage) {
      if (!saw_bed) {
        sum.bedtime_min = m.minute_of_day;
        saw_bed = true;
      }
      sum.waketime_min = m.minute_of_day;
      ++sum.in_bed_minutes;
      act_total += m.activity;
      ++act_cnt;
      if (m.stage == SleepStage::LIGHT_SLEEP || m.stage == SleepStage::DEEP_SLEEP) {
        ++sum.calm_sleep_minutes;
      }
      if (m.stage == SleepStage::DEEP_SLEEP) {
        ++sum.deep_calm_minutes;
      }
    }
    if (m.has_respiration) {
      resp_total += m.respiration_bpm;
      ++resp_cnt;
    }
  }
  if (act_cnt > 0) {
    sum.avg_activity = std::round((act_total / static_cast<float>(act_cnt)) * 10.0f) / 10.0f;
  }
  if (resp_cnt > 0) {
    sum.has_respiration = true;
    sum.avg_respiration_bpm = std::round((resp_total / static_cast<float>(resp_cnt)) * 10.0f) / 10.0f;
  }
  return sum;
}

std::string SleepEngine::export_last_night_json(RadarType radar_type) const {
  NightSummary s = compute_summary();
  std::ostringstream os;
  os << std::fixed << std::setprecision(1);
  os << "{\n";
  os << "  \"privacy\": { \"local_only\": true, \"cloud_uploads\": 0, \"has_camera\": false },\n";
  os << "  \"radar_model\": \"" << (radar_type == RadarType::MR60BHA1_60GHZ ? "MR60BHA1" : "HLK-LD2410B") << "\",\n";
  os << "  \"summary\": {\n";
  os << "    \"date\": \"" << s.date_iso << "\",\n";
  os << "    \"bedtime_min\": " << s.bedtime_min << ",\n";
  os << "    \"waketime_min\": " << s.waketime_min << ",\n";
  os << "    \"in_bed_minutes\": " << s.in_bed_minutes << ",\n";
  os << "    \"calm_sleep_minutes\": " << s.calm_sleep_minutes << ",\n";
  os << "    \"deep_calm_minutes\": " << s.deep_calm_minutes << ",\n";
  os << "    \"sleep_latency_minutes\": " << s.sleep_latency_minutes << ",\n";
  os << "    \"toss_count\": " << s.toss_count << ",\n";
  os << "    \"night_exit_count\": " << s.night_exit_count << ",\n";
  os << "    \"nightlight_triggers\": " << s.nightlight_triggers << ",\n";
  os << "    \"avg_activity\": " << s.avg_activity << ",\n";
  os << "    \"has_respiration\": " << (s.has_respiration ? "true" : "false") << ",\n";
  os << "    \"avg_respiration_bpm\": " << s.avg_respiration_bpm << "\n";
  os << "  },\n";
  os << "  \"timeline\": [\n";
  for (size_t i = 0; i < timeline_.size(); ++i) {
    const auto& m = timeline_[i];
    os << "    {\"m\": " << m.minute_of_day
       << ", \"act\": " << m.activity
       << ", \"stage\": \"" << sleep_stage_name(m.stage) << "\""
       << ", \"toss\": " << (m.toss_event ? "true" : "false")
       << ", \"nl\": " << (m.nightlight_on ? "true" : "false");
    if (m.has_respiration) {
      os << ", \"bpm\": " << m.respiration_bpm;
    }
    os << "}" << (i + 1 < timeline_.size() ? "," : "") << "\n";
  }
  os << "  ]\n";
  os << "}\n";
  return os.str();
}

}  // namespace sleephalo
