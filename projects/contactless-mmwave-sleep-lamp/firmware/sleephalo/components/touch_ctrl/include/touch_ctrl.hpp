#pragma once

#include <cstdint>

namespace sleephalo {

enum class TouchEvent : uint8_t {
  NONE = 0,
  SINGLE_TAP = 1,       // Toggle lamp or dismiss sunrise alarm
  DOUBLE_TAP = 2,       // Start/stop 4-7-8 breathing guidance
  LONG_HOLD_DIM = 3,    // Smooth continuous dimming tick
  LONG_HOLD_END = 4,    // Released after long hold (flips next dim direction)
};

struct TouchConfig {
  uint32_t debounce_ms = 30;
  uint32_t double_tap_window_ms = 350;
  uint32_t long_press_ms = 550;
  float dim_speed_per_sec = 0.45f;
};

/**
 * TTP223 capacitive touch gesture recognizer for the P06_Luna top copper electrode.
 * Handles debouncing, single tap, double tap, and bidirectional smooth dimming.
 */
class TouchController {
 public:
  explicit TouchController(const TouchConfig& cfg = TouchConfig{});
  void reset();

  // Poll at >= 20 Hz with raw TTP223 digital level (active high) and monotonic timestamp.
  TouchEvent update(bool raw_high, uint32_t now_ms, float& brightness_inout);

 private:
  TouchConfig cfg_;
  bool raw_last_ = false;
  uint32_t raw_change_ms_ = 0;
  bool stable_high_ = false;

  uint32_t press_start_ms_ = 0;
  uint32_t last_release_ms_ = 0;
  uint32_t last_dim_ms_ = 0;
  bool pending_single_tap_ = false;
  bool in_long_hold_ = false;
  int8_t dim_dir_ = 1;  // +1 brightening, -1 dimming
};

}  // namespace sleephalo
