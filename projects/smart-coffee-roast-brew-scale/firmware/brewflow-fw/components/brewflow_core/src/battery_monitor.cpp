#include "brewflow/battery_monitor.hpp"

#include <algorithm>
#include <array>
#include <cmath>

namespace brewflow {

namespace {
struct CurvePt {
  uint16_t mv;
  uint8_t pct;
};

// Typical 1S LiPo discharge curve under light ~70mA load
constexpr std::array<CurvePt, 11> kLipoCurve = {{
    {3300, 0},
    {3500, 5},
    {3620, 15},
    {3700, 25},
    {3750, 35},
    {3800, 50},
    {3860, 62},
    {3930, 75},
    {4020, 85},
    {4110, 95},
    {4200, 100},
}};
}  // namespace

BatteryMonitor::BatteryMonitor(double ema_alpha)
    : alpha_(std::clamp(ema_alpha, 0.02, 1.0)) {}

void BatteryMonitor::reset() {
  initialized_ = false;
  filtered_mv_f_ = 4000.0;
  filtered_mv_ = 4000;
  pct_ = 80;
}

uint8_t BatteryMonitor::voltage_to_soc_pct(uint16_t mv) {
  if (mv <= kLipoCurve.front().mv) return 0;
  if (mv >= kLipoCurve.back().mv) return 100;
  for (size_t i = 1; i < kLipoCurve.size(); ++i) {
    if (mv <= kLipoCurve[i].mv) {
      const auto& lo = kLipoCurve[i - 1];
      const auto& hi = kLipoCurve[i];
      const double ratio = static_cast<double>(mv - lo.mv) / static_cast<double>(hi.mv - lo.mv);
      return static_cast<uint8_t>(std::lround(lo.pct + ratio * (hi.pct - lo.pct)));
    }
  }
  return 100;
}

uint8_t BatteryMonitor::update_from_adc_mv(uint16_t adc_mv, double divider_ratio) {
  const double vbat = static_cast<double>(adc_mv) * divider_ratio;
  if (!initialized_) {
    filtered_mv_f_ = vbat;
    initialized_ = true;
  } else {
    filtered_mv_f_ = alpha_ * vbat + (1.0 - alpha_) * filtered_mv_f_;
  }
  filtered_mv_ = static_cast<uint16_t>(std::clamp(std::lround(filtered_mv_f_), 0L, 5000L));
  pct_ = voltage_to_soc_pct(filtered_mv_);
  return pct_;
}

}  // namespace brewflow
