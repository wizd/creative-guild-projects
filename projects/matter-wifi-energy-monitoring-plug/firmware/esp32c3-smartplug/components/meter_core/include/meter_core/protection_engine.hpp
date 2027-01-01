#pragma once

#include "meter_core/types.hpp"

namespace smartplug {

struct ProtectionDecision {
  bool gate_drive_on = false;
  bool state_changed = false;
  SwitchState state = SwitchState::Off;
  FaultReason event = FaultReason::None;
  uint32_t standby_elapsed_s = 0;
};

class ProtectionEngine {
 public:
  static constexpr double kMinSelvVoltageV = 4.5;
  static constexpr double kMaxSelvVoltageV = 25.5;
  static constexpr double kMaxBoardTempC = 75.0;
  static constexpr double kTempRecoveryC = 60.0;

  explicit ProtectionEngine(const ChannelConfig& cfg);

  void update_config(const ChannelConfig& cfg);

  // User or schedule command to turn channel ON/OFF.
  // Returns false if blocked by an uncleared latched fault.
  bool request_state(bool turn_on, uint64_t now_ms);

  // Explicitly clears a latched hardware/software protection fault (OCP/OVP/UVP/OTP).
  bool clear_fault(double current_temp_c = 25.0);

  // Evaluate latest calibrated measurements and return gate drive + state transition.
  ProtectionDecision evaluate(uint64_t now_ms, double voltage_v, double current_a,
                              double power_w, double board_temp_c);

  SwitchState state() const { return state_; }
  FaultReason last_event() const { return last_event_; }
  uint32_t standby_elapsed_s() const { return standby_elapsed_s_; }

 private:
  ChannelConfig cfg_;
  SwitchState state_ = SwitchState::Off;
  FaultReason last_event_ = FaultReason::None;

  uint64_t soft_start_begin_ms_ = 0;
  uint64_t ocp_begin_ms_ = 0;
  bool ocp_timing_ = false;

  uint64_t standby_begin_ms_ = 0;
  bool standby_timing_ = false;
  uint32_t standby_elapsed_s_ = 0;
};

}  // namespace smartplug
