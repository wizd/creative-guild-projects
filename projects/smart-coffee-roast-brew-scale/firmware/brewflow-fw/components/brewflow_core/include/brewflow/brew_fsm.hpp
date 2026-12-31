#pragma once

#include <cstdint>

#include "brewflow/flow_estimator.hpp"
#include "brewflow/types.hpp"
#include "brewflow/weight_filter.hpp"

namespace brewflow {

class BrewScaleEngine {
 public:
  explicit BrewScaleEngine(const ScaleConfig& cfg = ScaleConfig{},
                           const CalibrationData& cal = CalibrationData{});

  void set_calibration(const CalibrationData& cal);
  const CalibrationData& calibration() const { return cal_; }

  // Calibrate counts_per_gram using a known reference mass placed on the pan after tare.
  bool calibrate_known_mass(int32_t raw_counts, double known_mass_g);

  // Zero the scale at current raw reading.
  void tare(int32_t current_raw_counts);
  void tare_current();

  // Manual user controls (TTP223 touch keys or remote BLE/WS commands)
  void arm_auto_brew();
  void toggle_timer(uint32_t now_ms);
  void reset_timer();

  // Step the engine at 80Hz with latest HX711 24-bit signed raw count and monotonic timestamp.
  TelemetrySample process_sample(int32_t raw_counts, uint32_t ts_ms,
                                 uint16_t battery_mv = 4050, bool charging = false);

  BrewState state() const { return state_; }
  double final_weight_g() const { return final_weight_g_; }
  uint32_t timer_ms() const { return timer_ms_; }

 private:
  ScaleConfig cfg_;
  CalibrationData cal_;
  WeightFilter filter_;
  FlowEstimator flow_;

  int32_t last_raw_counts_ = 0;
  double tare_offset_g_ = 0.0;
  BrewState state_ = BrewState::IDLE;

  uint32_t timer_start_ms_ = 0;
  uint32_t timer_accum_ms_ = 0;
  uint32_t timer_ms_ = 0;

  bool pour_candidate_active_ = false;
  uint32_t pour_candidate_start_ms_ = 0;

  double peak_brew_weight_g_ = 0.0;
  double final_weight_g_ = 0.0;
};

}  // namespace brewflow
