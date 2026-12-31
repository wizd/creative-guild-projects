#pragma once

#include <array>
#include <cstddef>
#include <cstdint>

namespace brewflow {

// Computes instantaneous pour flow rate (g/s) via ordinary least squares (OLS)
// linear regression over a sliding time window, rejecting high-frequency HX711 noise.
class FlowEstimator {
 public:
  static constexpr size_t kMaxWindow = 64;

  explicit FlowEstimator(size_t window_samples = 40, double ema_alpha = 0.25);

  void reset();
  double update(uint32_t ts_ms, double weight_g);

  double flow_rate_gps() const { return smoothed_flow_gps_; }
  double raw_slope_gps() const { return raw_slope_gps_; }

 private:
  struct Point {
    double t_sec = 0.0;
    double w_g = 0.0;
  };

  size_t window_;
  double ema_alpha_;
  std::array<Point, kMaxWindow> buf_{};
  size_t head_ = 0;
  size_t count_ = 0;
  double raw_slope_gps_ = 0.0;
  double smoothed_flow_gps_ = 0.0;
};

}  // namespace brewflow
