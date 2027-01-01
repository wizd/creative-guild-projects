#pragma once

#include "thermostat_types.hpp"

namespace halo {

class HvacController {
 public:
  explicit HvacController(const HvacConfig& cfg = HvacConfig{});

  void set_config(const HvacConfig& cfg);
  const HvacConfig& config() const { return cfg_; }

  void set_mode(HvacMode mode, uint32_t now_s);
  void set_targets(float heat_target_c, float cool_target_c);
  void set_fan_always_on(bool always_on) { fan_always_on_ = always_on; }

  // Advance state machine at monotonic timestamp `now_s` (seconds).
  HvacStatus update(float current_temp_c, uint32_t now_s);

  const HvacStatus& status() const { return status_; }

 private:
  float clamp_setpoint(float t) const;
  float compute_pid(float error_c, uint32_t dt_s);
  void enforce_safety_interlock(RelayState& r) const;

  HvacConfig cfg_;
  HvacStatus status_{};
  float heat_target_c_ = 21.5f;
  float cool_target_c_ = 24.5f;
  bool fan_always_on_ = false;

  bool initialized_ = false;
  uint32_t last_tick_s_ = 0;

  // Timing guards (monotonic seconds; UINT32_MAX means never run yet)
  uint32_t last_cool_off_s_ = UINT32_MAX;
  uint32_t last_cool_on_s_ = 0;
  uint32_t last_heat_off_s_ = UINT32_MAX;
  uint32_t last_heat_on_s_ = 0;
  uint32_t fan_purge_until_s_ = 0;

  // PID internal state
  float integral_ = 0.0f;
  float prev_error_c_ = 0.0f;
};

}  // namespace halo
