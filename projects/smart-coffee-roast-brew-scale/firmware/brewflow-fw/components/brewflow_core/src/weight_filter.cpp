#include "brewflow/weight_filter.hpp"

#include <algorithm>
#include <cmath>

namespace brewflow {

WeightFilter::WeightFilter(const ScaleConfig& cfg) : cfg_(cfg) {}

void WeightFilter::reset(double initial_weight_g) {
  median_buf_.fill(initial_weight_g);
  median_idx_ = 0;
  median_count_ = 0;
  stable_buf_.fill(initial_weight_g);
  stable_idx_ = 0;
  stable_count_ = 0;
  kalman_x_ = initial_weight_g;
  kalman_p_ = 0.2;
  initialized_ = false;
  display_g_ = std::round(initial_weight_g * 10.0) / 10.0;
  if (std::fabs(display_g_) < cfg_.zero_snap_g) {
    display_g_ = 0.0;
  }
}

double WeightFilter::update(double raw_grams) {
  // 1. 5-point moving median rejects single/double-sample EMI spikes from HX711
  median_buf_[median_idx_] = raw_grams;
  median_idx_ = (median_idx_ + 1) % kMedianWindow;
  if (median_count_ < kMedianWindow) {
    ++median_count_;
  }

  std::array<double, kMedianWindow> sorted{};
  for (size_t i = 0; i < median_count_; ++i) {
    sorted[i] = median_buf_[i];
  }
  std::sort(sorted.begin(), sorted.begin() + static_cast<std::ptrdiff_t>(median_count_));
  const double median_val = sorted[median_count_ / 2];

  // 2. Adaptive 1D Kalman filter (fast response during pouring, tight smoothing at rest)
  if (!initialized_) {
    kalman_x_ = median_val;
    kalman_p_ = cfg_.kalman_r;
    initialized_ = true;
  } else {
    const double innovation = std::fabs(median_val - kalman_x_);
    const double q = (innovation > cfg_.dynamic_delta_g) ? cfg_.kalman_q_dynamic : cfg_.kalman_q_quiet;
    kalman_p_ += q;
    const double k = kalman_p_ / (kalman_p_ + cfg_.kalman_r);
    kalman_x_ = kalman_x_ + k * (median_val - kalman_x_);
    kalman_p_ = (1.0 - k) * kalman_p_;
  }

  // 3. Track rolling stability window
  stable_buf_[stable_idx_] = kalman_x_;
  stable_idx_ = (stable_idx_ + 1) % kStableWindow;
  if (stable_count_ < kStableWindow) {
    ++stable_count_;
  }

  // 4. 0.1g quantized display output with hysteresis deadband + zero-snap
  if (std::fabs(kalman_x_) <= cfg_.zero_snap_g) {
    display_g_ = 0.0;
  } else {
    const double candidate = std::round(kalman_x_ * 10.0) / 10.0;
    if (std::fabs(kalman_x_ - display_g_) >= (0.05 + cfg_.display_hysteresis_g)) {
      display_g_ = candidate;
    }
  }
  if (display_g_ == -0.0) {
    display_g_ = 0.0;
  }

  return kalman_x_;
}

bool WeightFilter::is_stable() const {
  if (stable_count_ < kStableWindow) {
    return false;
  }
  double lo = stable_buf_[0];
  double hi = stable_buf_[0];
  for (size_t i = 1; i < kStableWindow; ++i) {
    lo = std::min(lo, stable_buf_[i]);
    hi = std::max(hi, stable_buf_[i]);
  }
  return (hi - lo) <= 0.15;
}

}  // namespace brewflow
