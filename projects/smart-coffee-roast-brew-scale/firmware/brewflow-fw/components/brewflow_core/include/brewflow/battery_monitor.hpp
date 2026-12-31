#pragma once

#include <cstdint>

namespace brewflow {

class BatteryMonitor {
 public:
  explicit BatteryMonitor(double ema_alpha = 0.15);

  void reset();
  // Feed ADC pin millivolts (after 100k/100k divider, multiplier = 2.0)
  uint8_t update_from_adc_mv(uint16_t adc_mv, double divider_ratio = 2.0);

  uint16_t battery_mv() const { return filtered_mv_; }
  uint8_t battery_pct() const { return pct_; }
  bool is_low() const { return pct_ <= 15; }

  static uint8_t voltage_to_soc_pct(uint16_t mv);

 private:
  double alpha_;
  bool initialized_ = false;
  double filtered_mv_f_ = 4000.0;
  uint16_t filtered_mv_ = 4000;
  uint8_t pct_ = 80;
};

}  // namespace brewflow
