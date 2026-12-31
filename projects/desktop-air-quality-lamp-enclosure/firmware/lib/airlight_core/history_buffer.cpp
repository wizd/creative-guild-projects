#include "history_buffer.h"

namespace airlight {

HistoryBuffer::HistoryBuffer(uint32_t bucket_interval_s)
    : bucket_interval_s_(bucket_interval_s == 0 ? 300 : bucket_interval_s) {}

void HistoryBuffer::clear() {
  head_ = 0;
  count_ = 0;
  active_start_s_ = 0;
  sum_pm1_0_ = 0;
  sum_pm2_5_ = 0;
  sum_pm10_ = 0;
  active_samples_ = 0;
}

HistoryBucket HistoryBuffer::activeBucket() const {
  HistoryBucket b;
  if (active_samples_ == 0) {
    return b;
  }
  b.timestamp_s = active_start_s_;
  b.pm1_0 = static_cast<uint16_t>((sum_pm1_0_ + active_samples_ / 2U) / active_samples_);
  b.pm2_5 = static_cast<uint16_t>((sum_pm2_5_ + active_samples_ / 2U) / active_samples_);
  b.pm10 = static_cast<uint16_t>((sum_pm10_ + active_samples_ / 2U) / active_samples_);
  b.aqi_cn = calculateAqi(static_cast<float>(b.pm2_5), static_cast<float>(b.pm10), AqiStandard::CN_HJ633).aqi;
  b.aqi_us = calculateAqi(static_cast<float>(b.pm2_5), static_cast<float>(b.pm10), AqiStandard::US_EPA).aqi;
  b.samples = active_samples_;
  return b;
}

void HistoryBuffer::commitActive() {
  if (active_samples_ == 0) return;
  ring_[head_] = activeBucket();
  head_ = (head_ + 1) % kCapacity;
  if (count_ < kCapacity) {
    ++count_;
  }
  sum_pm1_0_ = 0;
  sum_pm2_5_ = 0;
  sum_pm10_ = 0;
  active_samples_ = 0;
}

void HistoryBuffer::addSample(uint32_t now_s, uint16_t pm1_0, uint16_t pm2_5, uint16_t pm10) {
  if (active_samples_ == 0) {
    active_start_s_ = now_s;
  } else if (now_s >= active_start_s_ && (now_s - active_start_s_) >= bucket_interval_s_) {
    commitActive();
    active_start_s_ = now_s;
  } else if (now_s < active_start_s_) {
    // Clock stepped backwards; start a clean bucket.
    commitActive();
    active_start_s_ = now_s;
  }

  sum_pm1_0_ += pm1_0;
  sum_pm2_5_ += pm2_5;
  sum_pm10_ += pm10;
  if (active_samples_ < 65535U) {
    ++active_samples_;
  }
}

void HistoryBuffer::rebaseTimestamps(uint32_t uptime_now_s, uint32_t epoch_now_s) {
  if (epoch_now_s <= uptime_now_s) return;
  const uint32_t boot_epoch_s = epoch_now_s - uptime_now_s;
  constexpr uint32_t kMinValidEpoch = 1700000000U;  // Nov 2023

  for (size_t i = 0; i < count_; ++i) {
    const size_t idx = (head_ + kCapacity - count_ + i) % kCapacity;
    if (ring_[idx].timestamp_s < kMinValidEpoch) {
      ring_[idx].timestamp_s += boot_epoch_s;
    }
  }
  if (active_samples_ > 0 && active_start_s_ < kMinValidEpoch) {
    active_start_s_ += boot_epoch_s;
  }
}

HistoryBucket HistoryBuffer::committedAt(size_t chrono_index) const {
  if (chrono_index >= count_) {
    return HistoryBucket{};
  }
  const size_t oldest = (head_ + kCapacity - count_) % kCapacity;
  return ring_[(oldest + chrono_index) % kCapacity];
}

size_t HistoryBuffer::queryRange(uint32_t range_seconds, HistoryBucket* out, size_t max_out) const {
  if (!out || max_out == 0) return 0;

  uint32_t latest_s = 0;
  if (active_samples_ > 0) {
    latest_s = active_start_s_;
  } else if (count_ > 0) {
    latest_s = committedAt(count_ - 1).timestamp_s;
  } else {
    return 0;
  }

  const uint32_t cutoff_s = (range_seconds == 0 || range_seconds >= latest_s)
                                ? 0
                                : (latest_s - range_seconds);

  size_t written = 0;
  for (size_t i = 0; i < count_ && written < max_out; ++i) {
    const HistoryBucket b = committedAt(i);
    if (b.timestamp_s >= cutoff_s) {
      out[written++] = b;
    }
  }
  if (active_samples_ > 0 && written < max_out) {
    const HistoryBucket live = activeBucket();
    if (live.timestamp_s >= cutoff_s) {
      out[written++] = live;
    }
  }
  return written;
}

}  // namespace airlight
