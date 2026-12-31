#include "touch_ctrl.hpp"

#include <algorithm>

namespace sleephalo {

TouchController::TouchController(const TouchConfig& cfg) : cfg_(cfg) {}

void TouchController::reset() {
  raw_last_ = false;
  raw_change_ms_ = 0;
  stable_high_ = false;
  press_start_ms_ = 0;
  last_release_ms_ = 0;
  last_dim_ms_ = 0;
  pending_single_tap_ = false;
  in_long_hold_ = false;
  dim_dir_ = 1;
}

TouchEvent TouchController::update(bool raw_high, uint32_t now_ms, float& brightness_inout) {
  if (raw_high != raw_last_) {
    raw_last_ = raw_high;
    raw_change_ms_ = now_ms;
  }

  bool prev_stable = stable_high_;
  if ((now_ms - raw_change_ms_) >= cfg_.debounce_ms) {
    stable_high_ = raw_last_;
  }

  // Rising edge: touch started
  if (stable_high_ && !prev_stable) {
    press_start_ms_ = now_ms;
    last_dim_ms_ = now_ms;
    in_long_hold_ = false;
    return TouchEvent::NONE;
  }

  // Active touch hold
  if (stable_high_) {
    if (!in_long_hold_ && (now_ms - press_start_ms_) >= cfg_.long_press_ms) {
      in_long_hold_ = true;
      pending_single_tap_ = false;
      last_dim_ms_ = now_ms;
      return TouchEvent::LONG_HOLD_DIM;
    }
    if (in_long_hold_) {
      float dt = static_cast<float>(now_ms - last_dim_ms_) / 1000.0f;
      last_dim_ms_ = now_ms;
      brightness_inout = std::clamp(
          brightness_inout + static_cast<float>(dim_dir_) * cfg_.dim_speed_per_sec * dt,
          0.03f, 1.0f);
      return TouchEvent::LONG_HOLD_DIM;
    }
    return TouchEvent::NONE;
  }

  // Falling edge: touch released
  if (!stable_high_ && prev_stable) {
    if (in_long_hold_) {
      in_long_hold_ = false;
      dim_dir_ = static_cast<int8_t>(-dim_dir_);
      return TouchEvent::LONG_HOLD_END;
    }
    if (pending_single_tap_ && (now_ms - last_release_ms_) <= cfg_.double_tap_window_ms) {
      pending_single_tap_ = false;
      return TouchEvent::DOUBLE_TAP;
    }
    pending_single_tap_ = true;
    last_release_ms_ = now_ms;
    return TouchEvent::NONE;
  }

  // Expire single-tap wait window
  if (pending_single_tap_ && (now_ms - last_release_ms_) > cfg_.double_tap_window_ms) {
    pending_single_tap_ = false;
    return TouchEvent::SINGLE_TAP;
  }

  return TouchEvent::NONE;
}

}  // namespace sleephalo
