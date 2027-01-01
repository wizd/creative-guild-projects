#pragma once

#include <cstdint>
#include <vector>

#include "meter_core/types.hpp"

namespace smartplug {

struct TriggeredSchedule {
  uint16_t rule_id = 0;
  uint8_t channel_id = 1;
  ScheduleAction action = ScheduleAction::Off;
};

// Offline-capable local schedule evaluator driven by ESP32 RTC / SNTP time.
class LocalScheduler {
 public:
  static constexpr size_t kMaxRules = 32;

  bool upsert_rule(const LocalScheduleRule& rule);
  bool remove_rule(uint16_t rule_id);
  void clear();
  const std::vector<LocalScheduleRule>& rules() const { return rules_; }

  // Evaluate all rules for current local date/time. Deduplicates within the same
  // calendar minute so each matching rule fires at most once per minute.
  std::vector<TriggeredSchedule> evaluate(const LocalDateTime& now);

 private:
  struct RuleEntry {
    LocalScheduleRule rule;
    int64_t last_fired_minute_key = -1;
  };

  static int64_t minute_key(const LocalDateTime& dt);
  std::vector<LocalScheduleRule> rules_;
  std::vector<int64_t> last_fired_keys_;
};

}  // namespace smartplug
