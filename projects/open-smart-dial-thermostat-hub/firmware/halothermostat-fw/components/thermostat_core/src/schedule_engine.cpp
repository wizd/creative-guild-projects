#include "schedule_engine.hpp"

#include <algorithm>

namespace halo {

ScheduleEngine::ScheduleEngine() {
  // Default energy-saving 7-day schedule (Mon-Fri work schedule, Sat-Sun comfort)
  const ScheduleBlock weekday[4] = {
      {390, 21.5f, 24.5f, false},   // 06:30 Wake
      {510, 18.0f, 26.5f, true},    // 08:30 Away Eco
      {1050, 22.0f, 24.0f, false},  // 17:30 Home
      {1350, 19.0f, 25.0f, true},   // 22:30 Sleep
  };
  const ScheduleBlock weekend[3] = {
      {480, 21.5f, 24.0f, false},   // 08:00 Wake
      {1080, 22.0f, 24.0f, false},  // 18:00 Evening
      {1380, 19.0f, 25.0f, true},   // 23:00 Sleep
  };
  for (uint8_t d = 0; d < 5; ++d) {
    set_day_schedule(d, weekday, 4);
  }
  for (uint8_t d = 5; d < 7; ++d) {
    set_day_schedule(d, weekend, 3);
  }
}

bool ScheduleEngine::set_day_schedule(uint8_t day_of_week, const ScheduleBlock* blocks, size_t count) {
  if (day_of_week >= 7 || blocks == nullptr || count == 0 || count > DaySchedule::kMaxBlocks) {
    return false;
  }
  DaySchedule ds;
  ds.count = count;
  for (size_t i = 0; i < count; ++i) {
    if (blocks[i].start_minute >= 1440) return false;
    ds.blocks[i] = blocks[i];
  }
  std::sort(ds.blocks.begin(), ds.blocks.begin() + static_cast<std::ptrdiff_t>(count),
            [](const ScheduleBlock& a, const ScheduleBlock& b) {
              return a.start_minute < b.start_minute;
            });
  week_[day_of_week] = ds;
  return true;
}

const DaySchedule& ScheduleEngine::day_schedule(uint8_t day_of_week) const {
  return week_[day_of_week % 7];
}

void ScheduleEngine::set_eco_bounds(float eco_heat_c, float eco_cool_c) {
  eco_heat_c_ = eco_heat_c;
  eco_cool_c_ = eco_cool_c;
}

void ScheduleEngine::set_away_eco(bool enabled) {
  away_eco_ = enabled;
  if (enabled) hold_active_ = false;
}

void ScheduleEngine::set_temporary_hold(float heat_c, float cool_c, uint32_t until_epoch_s) {
  hold_active_ = true;
  away_eco_ = false;
  hold_heat_c_ = heat_c;
  hold_cool_c_ = cool_c;
  hold_until_epoch_s_ = until_epoch_s;
}

void ScheduleEngine::clear_hold() { hold_active_ = false; }

ResolvedTarget ScheduleEngine::evaluate(uint8_t day_of_week, uint16_t minute_of_day, uint32_t now_epoch_s) {
  ResolvedTarget out;
  if (away_eco_) {
    out.heat_c = eco_heat_c_;
    out.cool_c = eco_cool_c_;
    out.active_preset = PresetMode::ECO_AWAY;
    out.eco_active = true;
    return out;
  }

  if (hold_active_) {
    if (hold_until_epoch_s_ == 0 || now_epoch_s < hold_until_epoch_s_) {
      out.heat_c = hold_heat_c_;
      out.cool_c = hold_cool_c_;
      out.active_preset = PresetMode::HOLD;
      out.eco_active = false;
      return out;
    }
    hold_active_ = false;
  }

  const uint8_t d = day_of_week % 7;
  const DaySchedule& today = week_[d];
  const ScheduleBlock* chosen = nullptr;

  for (size_t i = 0; i < today.count; ++i) {
    if (today.blocks[i].start_minute <= minute_of_day) {
      chosen = &today.blocks[i];
    }
  }
  // Before today's first block: wrap to yesterday's last block
  if (chosen == nullptr) {
    const DaySchedule& prev = week_[(d + 6) % 7];
    if (prev.count > 0) {
      chosen = &prev.blocks[prev.count - 1];
    }
  }

  if (chosen != nullptr) {
    out.heat_c = chosen->heat_c;
    out.cool_c = chosen->cool_c;
    out.eco_active = chosen->eco;
  }
  out.active_preset = PresetMode::SCHEDULE;
  return out;
}

}  // namespace halo
