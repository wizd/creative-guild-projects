#pragma once

#include <cstdint>

namespace halo {

// Dual-backend rotary bezel input:
//  - AS5600 12-bit contactless magnetic angle sensor (0..4095)
//  - Phase 1 96-pole axial ring quadrature Hall sensor pair (192 counts/rev 4x)
class RotaryInput {
 public:
  explicit RotaryInput(int32_t counts_per_detent = 4, float step_c = 0.5f);

  // Feed raw 12-bit AS5600 angle (0..4095). Returns delta temperature in Celsius (0.0 if < 1 detent).
  float feed_as5600_raw(uint16_t angle_12bit);

  // Feed quadrature Hall channels A & B (0/1). Returns delta temperature in Celsius.
  float feed_hall_quadrature(bool ch_a, bool ch_b);

  int32_t total_detents() const { return total_detents_; }

 private:
  int32_t counts_per_detent_ = 4;
  float step_c_ = 0.5f;
  bool as5600_init_ = false;
  uint16_t last_as5600_ = 0;
  int32_t as5600_accum_ = 0;

  bool hall_init_ = false;
  uint8_t last_hall_state_ = 0;
  int32_t hall_accum_ = 0;
  int32_t total_detents_ = 0;
};

class ProximityWake {
 public:
  explicit ProximityWake(uint16_t wake_threshold = 80, uint32_t sleep_timeout_s = 25);

  // Returns target backlight duty [0.05..1.0]
  float update(uint16_t vcnl4040_prox, bool rotary_activity, uint32_t now_s);
  bool is_awake() const { return awake_; }

 private:
  uint16_t wake_threshold_ = 80;
  uint32_t sleep_timeout_s_ = 25;
  bool awake_ = true;
  uint32_t last_activity_s_ = 0;
};

}  // namespace halo
