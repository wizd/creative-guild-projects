#pragma once

#include <array>
#include <cstddef>
#include <cstdint>

#include "thermostat_types.hpp"

namespace halo {

struct ScheduleBlock {
  uint16_t start_minute = 0;  // Minutes since 00:00 (0..1439)
  float heat_c = 20.5f;
  float cool_c = 24.5f;
  bool eco = false;
};

struct DaySchedule {
  static constexpr size_t kMaxBlocks = 6;
  std::array<ScheduleBlock, kMaxBlocks> blocks{};
  size_t count = 0;
};

struct ResolvedTarget {
  float heat_c = 21.0f;
  float cool_c = 24.5f;
  PresetMode active_preset = PresetMode::SCHEDULE;
  bool eco_active = false;
};

class ScheduleEngine {
 public:
  ScheduleEngine();

  // day_of_week: 0 = Monday .. 6 = Sunday
  bool set_day_schedule(uint8_t day_of_week, const ScheduleBlock* blocks, size_t count);
  const DaySchedule& day_schedule(uint8_t day_of_week) const;

  void set_eco_bounds(float eco_heat_c, float eco_cool_c);
  void set_away_eco(bool enabled);
  void set_temporary_hold(float heat_c, float cool_c, uint32_t until_epoch_s);
  void clear_hold();

  ResolvedTarget evaluate(uint8_t day_of_week, uint16_t minute_of_day, uint32_t now_epoch_s);

 private:
  std::array<DaySchedule, 7> week_{};
  float eco_heat_c_ = 17.5f;
  float eco_cool_c_ = 26.5f;
  bool away_eco_ = false;
  bool hold_active_ = false;
  float hold_heat_c_ = 21.5f;
  float hold_cool_c_ = 24.5f;
  uint32_t hold_until_epoch_s_ = 0;
};

}  // namespace halo
