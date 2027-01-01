#include "hvac_controller.hpp"

#include <algorithm>
#include <cmath>

namespace halo {

HvacController::HvacController(const HvacConfig& cfg) : cfg_(cfg) {}

void HvacController::set_config(const HvacConfig& cfg) { cfg_ = cfg; }

float HvacController::clamp_setpoint(float t) const {
  return std::clamp(t, cfg_.min_setpoint_c, cfg_.max_setpoint_c);
}

void HvacController::set_mode(HvacMode mode, uint32_t now_s) {
  if (mode == status_.mode) return;
  // Transitioning away from active heat/cool records stop timestamps for short-cycle guard
  if (status_.relays.y_cool && mode != HvacMode::COOL && mode != HvacMode::AUTO) {
    last_cool_off_s_ = now_s;
    status_.relays.y_cool = false;
    fan_purge_until_s_ = now_s + cfg_.fan_post_purge_s;
  }
  if (status_.relays.w_heat && mode != HvacMode::HEAT && mode != HvacMode::AUTO) {
    last_heat_off_s_ = now_s;
    status_.relays.w_heat = false;
    fan_purge_until_s_ = now_s + cfg_.fan_post_purge_s;
  }
  if (mode == HvacMode::OFF) {
    status_.relays = RelayState{};
    fan_purge_until_s_ = 0;
  }
  status_.mode = mode;
  integral_ = 0.0f;
}

void HvacController::set_targets(float heat_target_c, float cool_target_c) {
  heat_target_c_ = clamp_setpoint(heat_target_c);
  cool_target_c_ = clamp_setpoint(cool_target_c);
  if (cool_target_c_ < heat_target_c_ + cfg_.auto_deadband_c) {
    cool_target_c_ = clamp_setpoint(heat_target_c_ + cfg_.auto_deadband_c);
  }
}

float HvacController::compute_pid(float error_c, uint32_t dt_s) {
  if (dt_s == 0) return status_.pid_demand;
  const float dt = static_cast<float>(dt_s);
  integral_ = std::clamp(integral_ + error_c * dt, -300.0f, 300.0f);
  const float deriv = (error_c - prev_error_c_) / dt;
  prev_error_c_ = error_c;
  const float raw = cfg_.kp * error_c + cfg_.ki * integral_ + cfg_.kd * deriv;
  return std::clamp(raw, -1.0f, 1.0f);
}

void HvacController::enforce_safety_interlock(RelayState& r) const {
  // Hard electrical interlock: Heat (W) and Compressor Cool (Y) can NEVER be on simultaneously.
  if (r.w_heat && r.y_cool) {
    r.w_heat = false;
    r.y_cool = false;
  }
}

HvacStatus HvacController::update(float current_temp_c, uint32_t now_s) {
  uint32_t dt_s = 0;
  if (initialized_ && now_s >= last_tick_s_) {
    dt_s = now_s - last_tick_s_;
    if (status_.relays.w_heat) status_.heat_runtime_s += dt_s;
    if (status_.relays.y_cool) status_.cool_runtime_s += dt_s;
    if (status_.relays.g_fan) status_.fan_runtime_s += dt_s;
  } else {
    initialized_ = true;
  }
  last_tick_s_ = now_s;
  status_.lockout_remaining_s = 0;

  if (status_.mode == HvacMode::OFF) {
    status_.relays = RelayState{};
    status_.action = HvacAction::IDLE;
    status_.pid_demand = 0.0f;
    return status_;
  }

  if (status_.mode == HvacMode::FAN_ONLY) {
    status_.relays.w_heat = false;
    status_.relays.y_cool = false;
    status_.relays.g_fan = true;
    status_.action = HvacAction::FAN;
    status_.pid_demand = 0.0f;
    return status_;
  }

  const bool allow_heat = (status_.mode == HvacMode::HEAT || status_.mode == HvacMode::AUTO);
  const bool allow_cool = (status_.mode == HvacMode::COOL || status_.mode == HvacMode::AUTO);

  // Compute signed PID demand: positive = heating needed, negative = cooling needed
  float error_c = 0.0f;
  if (status_.mode == HvacMode::HEAT) {
    error_c = heat_target_c_ - current_temp_c;
  } else if (status_.mode == HvacMode::COOL) {
    error_c = cool_target_c_ - current_temp_c;
  } else {
    if (current_temp_c < heat_target_c_) {
      error_c = heat_target_c_ - current_temp_c;
    } else if (current_temp_c > cool_target_c_) {
      error_c = cool_target_c_ - current_temp_c;
    }
  }
  status_.pid_demand = compute_pid(error_c, dt_s);

  RelayState next = status_.relays;

  // --- Heating Stage (W) with hysteresis + min on/off anti-chatter ---
  if (next.w_heat) {
    const uint32_t on_time = now_s - last_heat_on_s_;
    const bool satisfied = current_temp_c >= (heat_target_c_ + cfg_.hysteresis_c);
    if (!allow_heat || (satisfied && on_time >= cfg_.min_heat_on_s)) {
      next.w_heat = false;
      last_heat_off_s_ = now_s;
      fan_purge_until_s_ = now_s + cfg_.fan_post_purge_s;
    }
  } else if (allow_heat && !next.y_cool) {
    const bool wants_heat = current_temp_c <= (heat_target_c_ - cfg_.hysteresis_c) ||
                            (current_temp_c < heat_target_c_ && status_.pid_demand >= 0.35f);
    if (wants_heat) {
      const bool off_guarded =
          (last_heat_off_s_ != UINT32_MAX) && ((now_s - last_heat_off_s_) < cfg_.min_heat_off_s);
      if (off_guarded) {
        status_.lockout_remaining_s = cfg_.min_heat_off_s - (now_s - last_heat_off_s_);
      } else {
        next.w_heat = true;
        last_heat_on_s_ = now_s;
      }
    }
  }

  // --- Cooling Compressor Stage (Y) with strict 5-minute (300s) short-cycle guard ---
  if (next.y_cool) {
    const uint32_t on_time = now_s - last_cool_on_s_;
    const bool satisfied = current_temp_c <= (cool_target_c_ - cfg_.hysteresis_c);
    if (!allow_cool || (satisfied && on_time >= cfg_.min_compressor_on_s)) {
      next.y_cool = false;
      last_cool_off_s_ = now_s;
      fan_purge_until_s_ = now_s + cfg_.fan_post_purge_s;
    }
  } else if (allow_cool && !next.w_heat) {
    const bool wants_cool = current_temp_c >= (cool_target_c_ + cfg_.hysteresis_c) ||
                            (current_temp_c > cool_target_c_ && status_.pid_demand <= -0.35f);
    if (wants_cool) {
      const bool off_guarded =
          (last_cool_off_s_ != UINT32_MAX) && ((now_s - last_cool_off_s_) < cfg_.min_compressor_off_s);
      if (off_guarded) {
        status_.lockout_remaining_s = cfg_.min_compressor_off_s - (now_s - last_cool_off_s_);
      } else {
        next.y_cool = true;
        last_cool_on_s_ = now_s;
      }
    }
  }

  enforce_safety_interlock(next);

  // Blower Fan (G): active during heating/cooling, post-purge, or fan-always-on
  const bool in_purge = (fan_purge_until_s_ > 0 && now_s < fan_purge_until_s_);
  next.g_fan = next.w_heat || next.y_cool || in_purge || fan_always_on_;
  next.ob_reversing = next.y_cool;

  status_.relays = next;
  if (next.w_heat) {
    status_.action = HvacAction::HEATING;
  } else if (next.y_cool) {
    status_.action = HvacAction::COOLING;
  } else if (status_.lockout_remaining_s > 0) {
    status_.action = HvacAction::LOCKED_OUT;
  } else if (next.g_fan) {
    status_.action = HvacAction::FAN;
  } else {
    status_.action = HvacAction::IDLE;
  }

  return status_;
}

}  // namespace halo
