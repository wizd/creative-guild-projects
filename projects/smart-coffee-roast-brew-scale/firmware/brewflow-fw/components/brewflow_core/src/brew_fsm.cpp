#include "brewflow/brew_fsm.hpp"

#include <algorithm>
#include <cmath>

#include "brewflow/battery_monitor.hpp"

namespace brewflow {

BrewScaleEngine::BrewScaleEngine(const ScaleConfig& cfg, const CalibrationData& cal)
    : cfg_(cfg), cal_(cal), filter_(cfg), flow_(40, 0.25) {}

void BrewScaleEngine::set_calibration(const CalibrationData& cal) {
  if (cal.counts_per_gram > 1.0) {
    cal_ = cal;
  }
}

bool BrewScaleEngine::calibrate_known_mass(int32_t raw_counts, double known_mass_g) {
  if (known_mass_g <= 1.0) {
    return false;
  }
  const double delta_counts = static_cast<double>(raw_counts - cal_.zero_offset);
  if (std::fabs(delta_counts) < 10.0) {
    return false;
  }
  cal_.counts_per_gram = delta_counts / known_mass_g;
  return true;
}

void BrewScaleEngine::tare(int32_t current_raw_counts) {
  last_raw_counts_ = current_raw_counts;
  const double gross_g = static_cast<double>(current_raw_counts - cal_.zero_offset) / cal_.counts_per_gram;
  tare_offset_g_ = gross_g;
  filter_.reset(0.0);
  flow_.reset();
  pour_candidate_active_ = false;
  if (state_ == BrewState::FINISHED) {
    reset_timer();
  }
}

void BrewScaleEngine::tare_current() {
  tare(last_raw_counts_);
}

void BrewScaleEngine::arm_auto_brew() {
  timer_accum_ms_ = 0;
  timer_ms_ = 0;
  peak_brew_weight_g_ = 0.0;
  final_weight_g_ = 0.0;
  pour_candidate_active_ = false;
  state_ = BrewState::ARMED;
}

void BrewScaleEngine::toggle_timer(uint32_t now_ms) {
  switch (state_) {
    case BrewState::IDLE:
    case BrewState::ARMED:
      timer_start_ms_ = now_ms;
      timer_accum_ms_ = 0;
      timer_ms_ = 0;
      peak_brew_weight_g_ = 0.0;
      state_ = BrewState::POURING;
      break;
    case BrewState::POURING:
      timer_accum_ms_ += (now_ms - timer_start_ms_);
      timer_ms_ = timer_accum_ms_;
      state_ = BrewState::PAUSED;
      break;
    case BrewState::PAUSED:
      timer_start_ms_ = now_ms;
      state_ = BrewState::POURING;
      break;
    case BrewState::FINISHED:
      reset_timer();
      break;
  }
}

void BrewScaleEngine::reset_timer() {
  timer_start_ms_ = 0;
  timer_accum_ms_ = 0;
  timer_ms_ = 0;
  peak_brew_weight_g_ = 0.0;
  final_weight_g_ = 0.0;
  pour_candidate_active_ = false;
  state_ = BrewState::IDLE;
}

TelemetrySample BrewScaleEngine::process_sample(int32_t raw_counts, uint32_t ts_ms,
                                                uint16_t battery_mv, bool charging) {
  last_raw_counts_ = raw_counts;
  const double gross_g = static_cast<double>(raw_counts - cal_.zero_offset) / cal_.counts_per_gram;
  const double net_raw_g = gross_g - tare_offset_g_;
  const double filtered_g = filter_.update(net_raw_g);
  const double display_g = filter_.display_weight_g();
  const double flow_gps = flow_.update(ts_ms, filtered_g);

  // State machine transitions
  if (state_ == BrewState::ARMED) {
    const bool pour_signal =
        (filtered_g >= cfg_.pour_start_weight_g) && (flow_gps >= cfg_.pour_start_flow_gps);
    if (pour_signal) {
      if (!pour_candidate_active_) {
        pour_candidate_active_ = true;
        pour_candidate_start_ms_ = ts_ms;
      } else if ((ts_ms - pour_candidate_start_ms_) >= cfg_.pour_start_debounce_ms) {
        // Confirmed first pour: backdate start time to first drop detection
        timer_start_ms_ = pour_candidate_start_ms_;
        timer_accum_ms_ = 0;
        timer_ms_ = ts_ms - timer_start_ms_;
        peak_brew_weight_g_ = filtered_g;
        pour_candidate_active_ = false;
        state_ = BrewState::POURING;
      }
    } else {
      pour_candidate_active_ = false;
    }
  } else if (state_ == BrewState::POURING) {
    timer_ms_ = timer_accum_ms_ + (ts_ms - timer_start_ms_);
    if (filtered_g > peak_brew_weight_g_) {
      peak_brew_weight_g_ = filtered_g;
    }
    // Auto-stop when brewer/server is lifted off the scale after a brew (>50g poured)
    const bool vessel_lifted =
        (peak_brew_weight_g_ >= 50.0) &&
        ((peak_brew_weight_g_ - filtered_g) >= cfg_.cup_removed_drop_g) &&
        (filtered_g < 10.0);
    if (vessel_lifted) {
      final_weight_g_ = std::round(peak_brew_weight_g_ * 10.0) / 10.0;
      timer_accum_ms_ = timer_ms_;
      state_ = BrewState::FINISHED;
    }
  }

  TelemetrySample out{};
  out.ts_ms = ts_ms;
  out.raw_weight_g = net_raw_g;
  out.filtered_weight_g = filtered_g;
  out.display_weight_g = display_g;
  out.flow_rate_gps = std::round(flow_gps * 10.0) / 10.0;
  out.timer_ms = timer_ms_;
  out.state = state_;
  out.battery_mv = battery_mv;
  out.battery_pct = BatteryMonitor::voltage_to_soc_pct(battery_mv);
  out.charging = charging;
  out.stable = filter_.is_stable();
  out.overload = gross_g >= cal_.max_gross_grams;
  return out;
}

}  // namespace brewflow
