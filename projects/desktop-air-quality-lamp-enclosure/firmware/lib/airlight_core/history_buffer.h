#pragma once

#include <stddef.h>
#include <stdint.h>

#include "aqi_calculator.h"

namespace airlight {

struct HistoryBucket {
  uint32_t timestamp_s = 0;
  uint16_t pm1_0 = 0;
  uint16_t pm2_5 = 0;
  uint16_t pm10 = 0;
  uint16_t aqi_cn = 0;
  uint16_t aqi_us = 0;
  uint16_t samples = 0;
};

class HistoryBuffer {
 public:
  static constexpr size_t kCapacity = 288;  // 24 hours at 5-minute buckets

  explicit HistoryBuffer(uint32_t bucket_interval_s = 300);

  void clear();

  // Add one sensor reading (typically every 5 seconds).
  void addSample(uint32_t now_s, uint16_t pm1_0, uint16_t pm2_5, uint16_t pm10);

  // Backfill earlier uptime-based timestamps once NTP epoch time becomes available.
  void rebaseTimestamps(uint32_t uptime_now_s, uint32_t epoch_now_s);

  size_t committedCount() const { return count_; }
  bool hasActive() const { return active_samples_ > 0; }
  HistoryBucket committedAt(size_t chrono_index) const;
  HistoryBucket activeBucket() const;

  // Fill `out` in chronological order with all points inside `range_seconds`
  // of the latest timestamp (includes the live active bucket if non-empty).
  size_t queryRange(uint32_t range_seconds, HistoryBucket* out, size_t max_out) const;

 private:
  void commitActive();

  uint32_t bucket_interval_s_;
  HistoryBucket ring_[kCapacity] = {};
  size_t head_ = 0;   // next write position
  size_t count_ = 0;  // number of committed entries

  uint32_t active_start_s_ = 0;
  uint32_t sum_pm1_0_ = 0;
  uint32_t sum_pm2_5_ = 0;
  uint32_t sum_pm10_ = 0;
  uint16_t active_samples_ = 0;
};

}  // namespace airlight
