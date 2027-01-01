#pragma once

#include <cstdint>

#include "current_filter.hpp"
#include "nvm_store.hpp"

namespace spindrive {

enum class DriveState : uint8_t {
  IDLE = 0,
  SOFT_START,
  RUNNING,
  BRAKING,
  RELIEF_PULSE,
  STALL_LOCKED,
  FAULT_OVERCURRENT,
  FAULT_LOW_BATTERY,
};

enum class DriveDir : uint8_t {
  NONE = 0,
  FWD,
  REV,
};

struct ControlInputs {
  bool sw_fwd = false;
  bool sw_rev = false;
  bool sw_mode = false;
  bool charging = false;
  float motor_current_ma = 0.0f;
  uint16_t vbat_mv = 3900U;
};

struct MotorOutput {
  uint8_t in1_pwm_pct = 0U;
  uint8_t in2_pwm_pct = 0U;
  bool brake_active = false;
  bool nsleep_high = false;
  DriveDir dir = DriveDir::NONE;
  uint8_t active_pwm_pct = 0U;
};

struct LedOutput {
  uint8_t ring_pwm_pct = 0U;
  bool tier_led[3] = {false, false, false};
  bool low_bat_warning = false;
};

struct TelemetrySample {
  uint32_t t_ms = 0U;
  DriveState state = DriveState::IDLE;
  DriveDir dir = DriveDir::NONE;
  uint8_t level = 1U;
  float i_raw_ma = 0.0f;
  float i_filt_ma = 0.0f;
  uint8_t pwm_pct = 0U;
  float torque_mnm = 0.0f;
  uint16_t vbat_mv = 3900U;
  bool ring_led_on = false;
  uint32_t total_screws = 0U;
};

const char* driveStateName(DriveState st);
const char* driveDirName(DriveDir d);

class TorqueController {
 public:
  explicit TorqueController(NvmStore& nvm);

  void init();
  void tick1ms(const ControlInputs& in);

  DriveState state() const { return state_; }
  DriveDir activeDir() const { return active_dir_; }
  const MotorOutput& motorOutput() const { return motor_out_; }
  const LedOutput& ledOutput() const { return led_out_; }
  const NvmRecord& config() const { return cfg_; }
  TelemetrySample telemetry() const;

  // Calibration & runtime API (called by button or USB-CDC)
  bool setTorqueLevel(uint8_t level);
  bool setThresholdsMa(uint16_t t1, uint16_t t2, uint16_t t3);
  bool setTimingParams(uint16_t soft_ms, uint16_t debounce_ms, uint16_t relief_ms);
  void resetStats();

 private:
  void enterState(DriveState next);
  void handleModeButton(bool pressed);
  void updateMotorOutput();
  void updateLeds(bool charging);
  void persist();

  NvmStore& nvm_;
  NvmRecord cfg_;
  CurrentFilter filter_;

  DriveState state_;
  DriveDir active_dir_;
  uint32_t uptime_ms_;
  uint32_t state_elapsed_ms_;
  uint32_t drive_elapsed_ms_;
  uint16_t stall_accum_ms_;
  uint8_t oc_accum_ticks_;
  uint16_t last_vbat_mv_;

  // Mode button & ring worklight state
  bool prev_mode_pressed_;
  uint16_t mode_hold_ms_;
  bool mode_long_handled_;
  bool ring_manual_override_;
  uint32_t ring_auto_off_remaining_ms_;

  MotorOutput motor_out_;
  LedOutput led_out_;
};

}  // namespace spindrive
