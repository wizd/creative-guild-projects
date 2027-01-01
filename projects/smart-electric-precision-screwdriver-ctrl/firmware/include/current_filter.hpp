#pragma once

#include <cstdint>

namespace spindrive {

// Dual-stage motor current filter:
// Stage 1: 3-sample median filter to reject brushed-DC commutator arcing spikes.
// Stage 2: Exponential Moving Average (EMA) IIR low-pass filter for smooth stall tracking.
class CurrentFilter {
 public:
  explicit CurrentFilter(float ema_alpha = 0.25f);

  void reset(float initial_ma = 0.0f);
  float update(float raw_ma);

  float raw() const { return last_raw_ma_; }
  float filtered() const { return filtered_ma_; }

  static float adcToMilliamps(uint16_t adc_raw);
  static float milliampsToTorqueMnm(float current_ma);
  static uint16_t torqueMnmToMilliamps(float torque_mnm);

 private:
  float alpha_;
  float window_[3];
  uint8_t window_idx_;
  bool seeded_;
  float last_raw_ma_;
  float filtered_ma_;
};

}  // namespace spindrive
