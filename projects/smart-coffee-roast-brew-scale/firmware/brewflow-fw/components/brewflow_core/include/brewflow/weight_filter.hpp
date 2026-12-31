#pragma once

#include <array>
#include <cstddef>

#include "brewflow/types.hpp"

namespace brewflow {

class WeightFilter {
 public:
  explicit WeightFilter(const ScaleConfig& cfg = ScaleConfig{});

  void reset(double initial_weight_g = 0.0);

  // Feed a raw calibrated sample in grams (at 80Hz); returns Kalman-filtered weight.
  double update(double raw_grams);

  // Returns 0.1g quantized display weight with anti-flicker deadband hysteresis and zero-snap.
  double display_weight_g() const { return display_g_; }
  double filtered_weight_g() const { return kalman_x_; }
  bool is_stable() const;

 private:
  static constexpr size_t kMedianWindow = 5;
  static constexpr size_t kStableWindow = 16;

  ScaleConfig cfg_;
  std::array<double, kMedianWindow> median_buf_{};
  size_t median_idx_ = 0;
  size_t median_count_ = 0;

  std::array<double, kStableWindow> stable_buf_{};
  size_t stable_idx_ = 0;
  size_t stable_count_ = 0;

  double kalman_x_ = 0.0;
  double kalman_p_ = 1.0;
  bool initialized_ = false;
  double display_g_ = 0.0;
};

}  // namespace brewflow
