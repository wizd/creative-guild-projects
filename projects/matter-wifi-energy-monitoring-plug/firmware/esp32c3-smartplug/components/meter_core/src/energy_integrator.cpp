#include "meter_core/energy_integrator.hpp"

#include <algorithm>
#include <cmath>

namespace smartplug {

const char* fault_reason_to_string(FaultReason reason) {
  switch (reason) {
    case FaultReason::None: return "NONE";
    case FaultReason::OverCurrent: return "OCP";
    case FaultReason::OverVoltage: return "OVP";
    case FaultReason::UnderVoltage: return "UVP";
    case FaultReason::OverTemperature: return "OTP";
    case FaultReason::StandbyAutoCutoff: return "STANDBY_CUTOFF";
  }
  return "UNKNOWN";
}

const char* switch_state_to_string(SwitchState state) {
  switch (state) {
    case SwitchState::Off: return "OFF";
    case SwitchState::SoftStart: return "SOFT_START";
    case SwitchState::On: return "ON";
    case SwitchState::FaultLatched: return "FAULT";
  }
  return "UNKNOWN";
}

EnergyIntegrator::EnergyIntegrator(const ChannelConfig& cfg) : cfg_(cfg) {}

void EnergyIntegrator::update_config(const ChannelConfig& cfg) { cfg_ = cfg; }

double EnergyIntegrator::ingest(const RawSample& sample, bool output_energized) {
  double v = std::max(0.0, sample.bus_voltage_v * cfg_.voltage_gain);
  double i = (sample.shunt_current_a + cfg_.current_offset_a) * cfg_.current_gain;

  // Noise-floor deadband (< 5 mA) and zero current when output switch is open.
  if (!output_energized || i < 0.005) {
    i = 0.0;
  }

  double p = v * i;

  if (has_prev_ && sample.timestamp_ms > prev_ts_ms_) {
    uint64_t dt_ms = sample.timestamp_ms - prev_ts_ms_;
    // Guard against stale gap jumps (> 60 s treated as discontinuity).
    if (dt_ms <= 60000) {
      double dt_hours = static_cast<double>(dt_ms) / 3600000.0;
      double delta_wh = 0.5 * (prev_power_w_ + p) * dt_hours;
      total_energy_wh_ += delta_wh;
      daily_energy_wh_ += delta_wh;
    }
  }

  voltage_v_ = v;
  current_a_ = i;
  power_w_ = p;
  if (p > peak_power_w_) peak_power_w_ = p;
  if (i > peak_current_a_) peak_current_a_ = i;

  has_prev_ = true;
  prev_ts_ms_ = sample.timestamp_ms;
  prev_power_w_ = p;
  return power_w_;
}

void EnergyIntegrator::reset_daily() { daily_energy_wh_ = 0.0; }

void EnergyIntegrator::reset_all() {
  has_prev_ = false;
  prev_ts_ms_ = 0;
  prev_power_w_ = 0.0;
  voltage_v_ = 0.0;
  current_a_ = 0.0;
  power_w_ = 0.0;
  peak_power_w_ = 0.0;
  peak_current_a_ = 0.0;
  total_energy_wh_ = 0.0;
  daily_energy_wh_ = 0.0;
}

}  // namespace smartplug
