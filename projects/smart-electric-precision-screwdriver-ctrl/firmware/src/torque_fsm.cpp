#include "torque_fsm.hpp"

#include <algorithm>

#include "spindrive_config.hpp"

namespace spindrive {

const char* driveStateName(DriveState st) {
  switch (st) {
    case DriveState::IDLE:
      return "IDLE";
    case DriveState::SOFT_START:
      return "SOFT_START";
    case DriveState::RUNNING:
      return "RUNNING";
    case DriveState::BRAKING:
      return "BRAKING";
    case DriveState::RELIEF_PULSE:
      return "RELIEF_PULSE";
    case DriveState::STALL_LOCKED:
      return "STALL_LOCKED";
    case DriveState::FAULT_OVERCURRENT:
      return "FAULT_OVERCURRENT";
    case DriveState::FAULT_LOW_BATTERY:
      return "FAULT_LOW_BATTERY";
  }
  return "UNKNOWN";
}

const char* driveDirName(DriveDir d) {
  switch (d) {
    case DriveDir::NONE:
      return "NONE";
    case DriveDir::FWD:
      return "FWD";
    case DriveDir::REV:
      return "REV";
  }
  return "NONE";
}

TorqueController::TorqueController(NvmStore& nvm)
    : nvm_(nvm),
      cfg_(makeDefaultNvmRecord()),
      filter_(0.25f),
      state_(DriveState::IDLE),
      active_dir_(DriveDir::NONE),
      uptime_ms_(0U),
      state_elapsed_ms_(0U),
      drive_elapsed_ms_(0U),
      stall_accum_ms_(0U),
      oc_accum_ticks_(0U),
      last_vbat_mv_(3900U),
      prev_mode_pressed_(false),
      mode_hold_ms_(0U),
      mode_long_handled_(false),
      ring_manual_override_(false),
      ring_auto_off_remaining_ms_(0U),
      motor_out_{},
      led_out_{} {}

void TorqueController::init() {
  if (!nvm_.load(cfg_)) {
    nvm_.save(cfg_);
  }
  filter_.reset(0.0f);
  state_ = DriveState::IDLE;
  active_dir_ = DriveDir::NONE;
  state_elapsed_ms_ = 0U;
  drive_elapsed_ms_ = 0U;
  stall_accum_ms_ = 0U;
  oc_accum_ticks_ = 0U;
  updateMotorOutput();
  updateLeds(false);
}

void TorqueController::enterState(DriveState next) {
  state_ = next;
  state_elapsed_ms_ = 0U;
  if (next == DriveState::IDLE) {
    active_dir_ = DriveDir::NONE;
    drive_elapsed_ms_ = 0U;
    stall_accum_ms_ = 0U;
    oc_accum_ticks_ = 0U;
  }
}

void TorqueController::persist() {
  nvm_.save(cfg_);
}

bool TorqueController::setTorqueLevel(uint8_t level) {
  if (level < 1U || level > 3U) {
    return false;
  }
  if (cfg_.active_level != level) {
    cfg_.active_level = level;
    persist();
  }
  return true;
}

bool TorqueController::setThresholdsMa(uint16_t t1, uint16_t t2, uint16_t t3) {
  if (!validateThresholds(t1, t2, t3)) {
    return false;
  }
  cfg_.thresh_ma[0] = t1;
  cfg_.thresh_ma[1] = t2;
  cfg_.thresh_ma[2] = t3;
  persist();
  return true;
}

bool TorqueController::setTimingParams(uint16_t soft_ms, uint16_t debounce_ms, uint16_t relief_ms) {
  if (soft_ms < 20U || soft_ms > 300U || debounce_ms < 5U || debounce_ms > 150U ||
      relief_ms > 80U) {
    return false;
  }
  cfg_.soft_start_ms = soft_ms;
  cfg_.stall_debounce_ms = debounce_ms;
  cfg_.relief_ms = relief_ms;
  persist();
  return true;
}

void TorqueController::resetStats() {
  cfg_.total_screws = 0U;
  cfg_.tier_screws[0] = 0U;
  cfg_.tier_screws[1] = 0U;
  cfg_.tier_screws[2] = 0U;
  cfg_.stall_trips = 0U;
  cfg_.oc_faults = 0U;
  persist();
}

void TorqueController::handleModeButton(bool pressed) {
  if (pressed) {
    if (!prev_mode_pressed_) {
      mode_hold_ms_ = 0U;
      mode_long_handled_ = false;
    } else if (mode_hold_ms_ < 60000U) {
      ++mode_hold_ms_;
    }
    if (!mode_long_handled_ && mode_hold_ms_ >= kModeLongPressMs) {
      ring_manual_override_ = !ring_manual_override_;
      mode_long_handled_ = true;
    }
  } else if (prev_mode_pressed_ && !mode_long_handled_ && state_ == DriveState::IDLE) {
    // Short press while idle cycles torque tier 1 -> 2 -> 3 -> 1
    uint8_t next_lvl = static_cast<uint8_t>((cfg_.active_level % 3U) + 1U);
    setTorqueLevel(next_lvl);
  }
  prev_mode_pressed_ = pressed;
}

void TorqueController::tick1ms(const ControlInputs& in) {
  ++uptime_ms_;
  ++state_elapsed_ms_;
  last_vbat_mv_ = in.vbat_mv;

  handleModeButton(in.sw_mode);

  const float filt_ma = filter_.update(in.motor_current_ma);
  const bool both_pressed = in.sw_fwd && in.sw_rev;
  const bool any_trigger = in.sw_fwd || in.sw_rev;
  const DriveDir req_dir =
      both_pressed ? DriveDir::NONE
                   : (in.sw_fwd ? DriveDir::FWD : (in.sw_rev ? DriveDir::REV : DriveDir::NONE));

  // Auto-off countdown for front 3-LED shadowless ring light
  if (ring_auto_off_remaining_ms_ > 0U && state_ == DriveState::IDLE) {
    --ring_auto_off_remaining_ms_;
  }

  // Low-voltage battery protection (protects 14500 Li-Ion from deep discharge)
  if (in.vbat_mv < kVbatLvcTripMv && state_ != DriveState::FAULT_LOW_BATTERY) {
    enterState(DriveState::FAULT_LOW_BATTERY);
  } else if (state_ == DriveState::FAULT_LOW_BATTERY) {
    if (in.vbat_mv >= kVbatLvcRecoverMv && !any_trigger) {
      enterState(DriveState::IDLE);
    }
    updateMotorOutput();
    updateLeds(in.charging);
    return;
  }

  // Safety interlock: simultaneous FWD + REV immediately halts drive
  if (both_pressed &&
      (state_ == DriveState::SOFT_START || state_ == DriveState::RUNNING ||
       state_ == DriveState::BRAKING || state_ == DriveState::RELIEF_PULSE)) {
    enterState(DriveState::IDLE);
    updateMotorOutput();
    updateLeds(in.charging);
    return;
  }

  // Hard overcurrent guard (bypasses inrush blanking for shorted-motor protection)
  if (state_ == DriveState::SOFT_START || state_ == DriveState::RUNNING) {
    if (in.motor_current_ma >= static_cast<float>(kHardOvercurrentMa)) {
      if (oc_accum_ticks_ < 255U) {
        ++oc_accum_ticks_;
      }
      if (oc_accum_ticks_ >= kHardOcTicks) {
        ++cfg_.oc_faults;
        persist();
        enterState(DriveState::FAULT_OVERCURRENT);
        updateMotorOutput();
        updateLeds(in.charging);
        return;
      }
    } else {
      oc_accum_ticks_ = 0U;
    }
  }

  const uint16_t active_thresh_ma = cfg_.thresh_ma[cfg_.active_level - 1U];

  switch (state_) {
    case DriveState::IDLE: {
      if (req_dir != DriveDir::NONE) {
        active_dir_ = req_dir;
        drive_elapsed_ms_ = 0U;
        stall_accum_ms_ = 0U;
        oc_accum_ticks_ = 0U;
        ring_auto_off_remaining_ms_ = kRingLightAutoOffMs;
        filter_.reset(in.motor_current_ma);
        enterState(DriveState::SOFT_START);
      }
      break;
    }

    case DriveState::SOFT_START: {
      if (req_dir != active_dir_) {
        enterState(DriveState::IDLE);
        break;
      }
      ++drive_elapsed_ms_;
      ring_auto_off_remaining_ms_ = kRingLightAutoOffMs;
      if (state_elapsed_ms_ >= cfg_.soft_start_ms) {
        enterState(DriveState::RUNNING);
      }
      break;
    }

    case DriveState::RUNNING: {
      if (req_dir != active_dir_) {
        enterState(DriveState::IDLE);
        break;
      }
      ++drive_elapsed_ms_;
      ring_auto_off_remaining_ms_ = kRingLightAutoOffMs;

      // Enforce stall current limit after initial inrush blanking window
      if (drive_elapsed_ms_ >= kInrushBlankingMs &&
          filt_ma >= static_cast<float>(active_thresh_ma)) {
        ++stall_accum_ms_;
        if (stall_accum_ms_ >= cfg_.stall_debounce_ms) {
          ++cfg_.stall_trips;
          if (active_dir_ == DriveDir::FWD) {
            ++cfg_.total_screws;
            ++cfg_.tier_screws[cfg_.active_level - 1U];
          }
          persist();
          enterState(DriveState::BRAKING);
        }
      } else {
        stall_accum_ms_ = 0U;
      }
      break;
    }

    case DriveState::BRAKING: {
      // H-bridge active short-brake stops rotor inertia cleanly
      if (state_elapsed_ms_ >= kActiveBrakeMs) {
        if (cfg_.relief_ms > 0U) {
          enterState(DriveState::RELIEF_PULSE);
        } else {
          enterState(DriveState::STALL_LOCKED);
        }
      }
      break;
    }

    case DriveState::RELIEF_PULSE: {
      // Brief reverse torque-relief pulse prevents bit binding in screw head
      if (state_elapsed_ms_ >= cfg_.relief_ms) {
        enterState(DriveState::STALL_LOCKED);
      }
      break;
    }

    case DriveState::STALL_LOCKED: {
      // Stay safely latched until user releases trigger switch
      if (!any_trigger) {
        enterState(DriveState::IDLE);
      }
      break;
    }

    case DriveState::FAULT_OVERCURRENT: {
      // Require trigger release to clear hard overcurrent latch
      if (!any_trigger) {
        enterState(DriveState::IDLE);
      }
      break;
    }

    case DriveState::FAULT_LOW_BATTERY:
      break;
  }

  updateMotorOutput();
  updateLeds(in.charging);
}

void TorqueController::updateMotorOutput() {
  motor_out_ = MotorOutput{};

  switch (state_) {
    case DriveState::SOFT_START: {
      uint32_t span = kMaxPwmPct - kSoftStartMinPwmPct;
      uint32_t pct = kSoftStartMinPwmPct +
                     (span * std::min<uint32_t>(state_elapsed_ms_, cfg_.soft_start_ms)) /
                         std::max<uint16_t>(1U, cfg_.soft_start_ms);
      uint8_t duty = static_cast<uint8_t>(std::min<uint32_t>(pct, kMaxPwmPct));
      motor_out_.nsleep_high = true;
      motor_out_.dir = active_dir_;
      motor_out_.active_pwm_pct = duty;
      if (active_dir_ == DriveDir::FWD) {
        motor_out_.in1_pwm_pct = duty;
      } else if (active_dir_ == DriveDir::REV) {
        motor_out_.in2_pwm_pct = duty;
      }
      break;
    }

    case DriveState::RUNNING: {
      motor_out_.nsleep_high = true;
      motor_out_.dir = active_dir_;
      motor_out_.active_pwm_pct = kMaxPwmPct;
      if (active_dir_ == DriveDir::FWD) {
        motor_out_.in1_pwm_pct = kMaxPwmPct;
      } else if (active_dir_ == DriveDir::REV) {
        motor_out_.in2_pwm_pct = kMaxPwmPct;
      }
      break;
    }

    case DriveState::BRAKING: {
      // DRV8837C active brake: IN1=1, IN2=1, nSLEEP=1
      motor_out_.nsleep_high = true;
      motor_out_.brake_active = true;
      motor_out_.in1_pwm_pct = 100U;
      motor_out_.in2_pwm_pct = 100U;
      motor_out_.dir = DriveDir::NONE;
      motor_out_.active_pwm_pct = 0U;
      break;
    }

    case DriveState::RELIEF_PULSE: {
      // Brief reverse pulse opposite to active_dir_
      DriveDir rev_dir = (active_dir_ == DriveDir::FWD) ? DriveDir::REV : DriveDir::FWD;
      motor_out_.nsleep_high = true;
      motor_out_.dir = rev_dir;
      motor_out_.active_pwm_pct = kReliefPulsePwmPct;
      if (rev_dir == DriveDir::FWD) {
        motor_out_.in1_pwm_pct = kReliefPulsePwmPct;
      } else {
        motor_out_.in2_pwm_pct = kReliefPulsePwmPct;
      }
      break;
    }

    case DriveState::IDLE:
    case DriveState::STALL_LOCKED:
    case DriveState::FAULT_OVERCURRENT:
    case DriveState::FAULT_LOW_BATTERY:
      // Safe coast / sleep
      motor_out_.nsleep_high = false;
      break;
  }
}

void TorqueController::updateLeds(bool charging) {
  led_out_ = LedOutput{};

  bool ring_on = ring_manual_override_ || (ring_auto_off_remaining_ms_ > 0U) ||
                 (state_ == DriveState::SOFT_START) || (state_ == DriveState::RUNNING);
  led_out_.ring_pwm_pct = ring_on ? 100U : 0U;

  if (state_ == DriveState::FAULT_LOW_BATTERY || last_vbat_mv_ < 3300U) {
    led_out_.low_bat_warning = true;
    bool blink = ((uptime_ms_ / 250U) % 2U) == 0U;
    led_out_.tier_led[0] = blink;
    led_out_.tier_led[1] = false;
    led_out_.tier_led[2] = false;
    return;
  }

  if (charging && state_ == DriveState::IDLE) {
    uint32_t phase = (uptime_ms_ / 400U) % 3U;
    led_out_.tier_led[0] = true;
    led_out_.tier_led[1] = (phase >= 1U);
    led_out_.tier_led[2] = (phase >= 2U);
    return;
  }

  // Standard 3-tier torque display: 1, 2, or 3 lit LEDs
  led_out_.tier_led[0] = (cfg_.active_level >= 1U);
  led_out_.tier_led[1] = (cfg_.active_level >= 2U);
  led_out_.tier_led[2] = (cfg_.active_level >= 3U);
}

TelemetrySample TorqueController::telemetry() const {
  TelemetrySample s{};
  s.t_ms = uptime_ms_;
  s.state = state_;
  s.dir = motor_out_.dir;
  s.level = cfg_.active_level;
  s.i_raw_ma = filter_.raw();
  s.i_filt_ma = filter_.filtered();
  s.pwm_pct = motor_out_.active_pwm_pct;
  s.torque_mnm = CurrentFilter::milliampsToTorqueMnm(filter_.filtered());
  s.vbat_mv = last_vbat_mv_;
  s.ring_led_on = led_out_.ring_pwm_pct > 0U;
  s.total_screws = cfg_.total_screws;
  return s;
}

}  // namespace spindrive
