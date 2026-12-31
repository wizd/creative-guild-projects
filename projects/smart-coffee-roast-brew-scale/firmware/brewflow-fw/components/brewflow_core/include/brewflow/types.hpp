#pragma once

#include <cstdint>

namespace brewflow {

enum class BrewState : uint8_t {
  IDLE = 0,
  ARMED = 1,
  POURING = 2,
  PAUSED = 3,
  FINISHED = 4,
};

enum class CommandAction : uint8_t {
  NONE = 0,
  TARE = 1,
  TIMER_TOGGLE = 2,
  TIMER_RESET = 3,
  ARM_AUTO = 4,
};

struct CalibrationData {
  int32_t zero_offset = 0;
  double counts_per_gram = 420.0;  // Typical 1kg parallel beam + HX711 gain 128
  double max_gross_grams = 1000.0; // Phase 1 load cell rating
};

struct ScaleConfig {
  double sample_rate_hz = 80.0;
  double kalman_q_quiet = 0.002;
  double kalman_q_dynamic = 0.18;
  double kalman_r = 0.06;
  double dynamic_delta_g = 0.35;
  double display_hysteresis_g = 0.035;
  double zero_snap_g = 0.08;
  double pour_start_weight_g = 0.6;
  double pour_start_flow_gps = 0.35;
  uint32_t pour_start_debounce_ms = 250;
  double cup_removed_drop_g = 40.0;
};

struct TelemetrySample {
  uint32_t ts_ms = 0;
  double raw_weight_g = 0.0;
  double filtered_weight_g = 0.0;
  double display_weight_g = 0.0;  // Quantized 0.1g resolution
  double flow_rate_gps = 0.0;
  uint32_t timer_ms = 0;
  BrewState state = BrewState::IDLE;
  uint8_t battery_pct = 100;
  uint16_t battery_mv = 4150;
  bool charging = false;
  bool stable = true;
  bool overload = false;
};

inline const char* brew_state_name(BrewState s) {
  switch (s) {
    case BrewState::IDLE: return "idle";
    case BrewState::ARMED: return "armed";
    case BrewState::POURING: return "pouring";
    case BrewState::PAUSED: return "paused";
    case BrewState::FINISHED: return "finished";
  }
  return "idle";
}

}  // namespace brewflow
