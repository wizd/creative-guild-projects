#pragma once

#include "meter_core/types.hpp"

namespace smartplug {

class EnergyIntegrator {
 public:
  explicit EnergyIntegrator(const ChannelConfig& cfg);

  void update_config(const ChannelConfig& cfg);

  // Processes a new timestamped sample using trapezoidal integration for Wh.
  // Returns calibrated instantaneous power in Watts.
  double ingest(const RawSample& sample, bool output_energized);

  void reset_daily();
  void reset_all();

  double voltage_v() const { return voltage_v_; }
  double current_a() const { return current_a_; }
  double power_w() const { return power_w_; }
  double peak_power_w() const { return peak_power_w_; }
  double peak_current_a() const { return peak_current_a_; }
  double total_energy_wh() const { return total_energy_wh_; }
  double daily_energy_wh() const { return daily_energy_wh_; }

 private:
  ChannelConfig cfg_;
  bool has_prev_ = false;
  uint64_t prev_ts_ms_ = 0;
  double prev_power_w_ = 0.0;

  double voltage_v_ = 0.0;
  double current_a_ = 0.0;
  double power_w_ = 0.0;
  double peak_power_w_ = 0.0;
  double peak_current_a_ = 0.0;
  double total_energy_wh_ = 0.0;
  double daily_energy_wh_ = 0.0;
};

}  // namespace smartplug
