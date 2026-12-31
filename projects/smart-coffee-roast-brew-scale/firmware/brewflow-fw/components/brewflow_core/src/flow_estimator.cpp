#include "brewflow/flow_estimator.hpp"

#include <algorithm>
#include <cmath>

namespace brewflow {

FlowEstimator::FlowEstimator(size_t window_samples, double ema_alpha)
    : window_(std::clamp<size_t>(window_samples, 4, kMaxWindow)),
      ema_alpha_(std::clamp(ema_alpha, 0.05, 1.0)) {}

void FlowEstimator::reset() {
  head_ = 0;
  count_ = 0;
  raw_slope_gps_ = 0.0;
  smoothed_flow_gps_ = 0.0;
}

double FlowEstimator::update(uint32_t ts_ms, double weight_g) {
  const double t_sec = static_cast<double>(ts_ms) * 0.001;
  buf_[head_] = Point{t_sec, weight_g};
  head_ = (head_ + 1) % window_;
  if (count_ < window_) {
    ++count_;
  }

  if (count_ < 4) {
    raw_slope_gps_ = 0.0;
    smoothed_flow_gps_ = 0.0;
    return 0.0;
  }

  // Ordinary least squares slope dW/dt shifted around mean time for numerical stability
  double sum_t = 0.0;
  double sum_w = 0.0;
  for (size_t i = 0; i < count_; ++i) {
    sum_t += buf_[i].t_sec;
    sum_w += buf_[i].w_g;
  }
  const double mean_t = sum_t / static_cast<double>(count_);
  const double mean_w = sum_w / static_cast<double>(count_);

  double num = 0.0;
  double den = 0.0;
  for (size_t i = 0; i < count_; ++i) {
    const double dt = buf_[i].t_sec - mean_t;
    const double dw = buf_[i].w_g - mean_w;
    num += dt * dw;
    den += dt * dt;
  }

  if (den < 1e-6) {
    raw_slope_gps_ = 0.0;
  } else {
    raw_slope_gps_ = num / den;
  }

  // Clamp tiny idle drift to zero and prevent negative display rates during pouring
  const double clamped = (raw_slope_gps_ < 0.08) ? 0.0 : raw_slope_gps_;
  smoothed_flow_gps_ = ema_alpha_ * clamped + (1.0 - ema_alpha_) * smoothed_flow_gps_;
  if (smoothed_flow_gps_ < 0.05) {
    smoothed_flow_gps_ = 0.0;
  }
  return smoothed_flow_gps_;
}

}  // namespace brewflow
