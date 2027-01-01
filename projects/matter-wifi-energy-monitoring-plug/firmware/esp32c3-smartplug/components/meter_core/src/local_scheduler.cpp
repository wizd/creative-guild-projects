#include "meter_core/local_scheduler.hpp"

#include <cstddef>

namespace smartplug {

bool LocalScheduler::upsert_rule(const LocalScheduleRule& rule) {
  if (rule.channel_id < 1 || rule.channel_id > kChannelCount) return false;
  if (rule.hour > 23 || rule.minute > 59) return false;

  for (size_t i = 0; i < rules_.size(); ++i) {
    if (rules_[i].id == rule.id) {
      rules_[i] = rule;
      last_fired_keys_[i] = -1;
      return true;
    }
  }
  if (rules_.size() >= kMaxRules) return false;
  rules_.push_back(rule);
  last_fired_keys_.push_back(-1);
  return true;
}

bool LocalScheduler::remove_rule(uint16_t rule_id) {
  for (size_t i = 0; i < rules_.size(); ++i) {
    if (rules_[i].id == rule_id) {
      rules_.erase(rules_.begin() + static_cast<ptrdiff_t>(i));
      last_fired_keys_.erase(last_fired_keys_.begin() + static_cast<ptrdiff_t>(i));
      return true;
    }
  }
  return false;
}

void LocalScheduler::clear() {
  rules_.clear();
  last_fired_keys_.clear();
}

int64_t LocalScheduler::minute_key(const LocalDateTime& dt) {
  return ((((static_cast<int64_t>(dt.year) * 13 + dt.month) * 32 + dt.day) * 24 + dt.hour) * 60 +
          dt.minute);
}

std::vector<TriggeredSchedule> LocalScheduler::evaluate(const LocalDateTime& now) {
  std::vector<TriggeredSchedule> fired;
  if (now.weekday > 6 || now.hour > 23 || now.minute > 59) return fired;

  int64_t key = minute_key(now);
  uint8_t day_bit = static_cast<uint8_t>(1U << now.weekday);

  for (size_t i = 0; i < rules_.size(); ++i) {
    const auto& r = rules_[i];
    if (!r.enabled) continue;
    if ((r.weekday_mask & day_bit) == 0) continue;
    if (r.hour != now.hour || r.minute != now.minute) continue;
    if (last_fired_keys_[i] == key) continue;

    last_fired_keys_[i] = key;
    fired.push_back({r.id, r.channel_id, r.action});
  }
  return fired;
}

}  // namespace smartplug
