#include "meter_core/protection_engine.hpp"

namespace smartplug {

ProtectionEngine::ProtectionEngine(const ChannelConfig& cfg) : cfg_(cfg) {}

void ProtectionEngine::update_config(const ChannelConfig& cfg) { cfg_ = cfg; }

bool ProtectionEngine::request_state(bool turn_on, uint64_t now_ms) {
  if (!turn_on) {
    if (state_ != SwitchState::FaultLatched) {
      state_ = SwitchState::Off;
    }
    ocp_timing_ = false;
    standby_timing_ = false;
    standby_elapsed_s_ = 0;
    return true;
  }

  if (state_ == SwitchState::FaultLatched) {
    return false;
  }

  if (state_ == SwitchState::Off) {
    state_ = SwitchState::SoftStart;
    soft_start_begin_ms_ = now_ms;
    last_event_ = FaultReason::None;
    ocp_timing_ = false;
    standby_timing_ = false;
    standby_elapsed_s_ = 0;
  }
  return true;
}

bool ProtectionEngine::clear_fault(double current_temp_c) {
  if (state_ != SwitchState::FaultLatched) {
    return true;
  }
  if (last_event_ == FaultReason::OverTemperature && current_temp_c > kTempRecoveryC) {
    return false;
  }
  state_ = SwitchState::Off;
  last_event_ = FaultReason::None;
  ocp_timing_ = false;
  standby_timing_ = false;
  standby_elapsed_s_ = 0;
  return true;
}

ProtectionDecision ProtectionEngine::evaluate(uint64_t now_ms, double voltage_v,
                                              double current_a, double power_w,
                                              double board_temp_c) {
  SwitchState prev = state_;

  // 1. Thermal cutoff takes highest priority regardless of soft-start.
  if (board_temp_c >= kMaxBoardTempC) {
    if (state_ != SwitchState::FaultLatched) {
      state_ = SwitchState::FaultLatched;
      last_event_ = FaultReason::OverTemperature;
    }
    standby_timing_ = false;
    standby_elapsed_s_ = 0;
    return {false, state_ != prev, state_, last_event_, 0};
  }

  if (state_ == SwitchState::Off || state_ == SwitchState::FaultLatched) {
    standby_timing_ = false;
    standby_elapsed_s_ = 0;
    return {false, false, state_, last_event_, 0};
  }

  // 2. SELV Voltage Window Protection (4.5 V .. 25.5 V)
  if (voltage_v > kMaxSelvVoltageV) {
    state_ = SwitchState::FaultLatched;
    last_event_ = FaultReason::OverVoltage;
    standby_timing_ = false;
    standby_elapsed_s_ = 0;
    return {false, true, state_, last_event_, 0};
  }
  if (voltage_v < kMinSelvVoltageV) {
    state_ = SwitchState::FaultLatched;
    last_event_ = FaultReason::UnderVoltage;
    standby_timing_ = false;
    standby_elapsed_s_ = 0;
    return {false, true, state_, last_event_, 0};
  }

  // 3. Soft-Start Transition
  if (state_ == SwitchState::SoftStart) {
    // Hard short-circuit trip even during soft-start (> 1.5x max current)
    if (current_a > cfg_.max_current_a * 1.5) {
      state_ = SwitchState::FaultLatched;
      last_event_ = FaultReason::OverCurrent;
      return {false, true, state_, last_event_, 0};
    }
    if (now_ms >= soft_start_begin_ms_ &&
        static_cast<double>(now_ms - soft_start_begin_ms_) >= cfg_.soft_start_ms) {
      state_ = SwitchState::On;
    } else {
      return {true, state_ != prev, state_, last_event_, 0};
    }
  }

  // 4. Instantaneous Over-Current Protection (OCP)
  if (current_a > cfg_.max_current_a) {
    if (!ocp_timing_) {
      ocp_timing_ = true;
      ocp_begin_ms_ = now_ms;
    }
    // Immediate trip if >= 1.25x limit or sustained past ocp_trip_ms (default 10 ms)
    bool severe = current_a >= cfg_.max_current_a * 1.25;
    bool sustained = now_ms >= ocp_begin_ms_ &&
                     static_cast<double>(now_ms - ocp_begin_ms_) >= cfg_.ocp_trip_ms;
    if (severe || sustained) {
      state_ = SwitchState::FaultLatched;
      last_event_ = FaultReason::OverCurrent;
      ocp_timing_ = false;
      standby_timing_ = false;
      standby_elapsed_s_ = 0;
      return {false, true, state_, last_event_, 0};
    }
  } else {
    ocp_timing_ = false;
  }

  // 5. Standby Auto-Cutoff (< 0.5 W continuously for >= 10 minutes)
  if (cfg_.standby_enabled) {
    if (power_w < cfg_.standby_threshold_w) {
      if (!standby_timing_) {
        standby_timing_ = true;
        standby_begin_ms_ = now_ms;
        standby_elapsed_s_ = 0;
      } else if (now_ms >= standby_begin_ms_) {
        standby_elapsed_s_ = static_cast<uint32_t>((now_ms - standby_begin_ms_) / 1000ULL);
      }

      if (standby_elapsed_s_ >= cfg_.standby_duration_s) {
        state_ = SwitchState::Off;
        last_event_ = FaultReason::StandbyAutoCutoff;
        standby_timing_ = false;
        uint32_t elapsed = standby_elapsed_s_;
        standby_elapsed_s_ = 0;
        return {false, true, state_, last_event_, elapsed};
      }
    } else if (power_w >= cfg_.standby_threshold_w + cfg_.standby_hysteresis_w) {
      standby_timing_ = false;
      standby_elapsed_s_ = 0;
    }
  } else {
    standby_timing_ = false;
    standby_elapsed_s_ = 0;
  }

  return {true, state_ != prev, state_, last_event_, standby_elapsed_s_};
}

}  // namespace smartplug
