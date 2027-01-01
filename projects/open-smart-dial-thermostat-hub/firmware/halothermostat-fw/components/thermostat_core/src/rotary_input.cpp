#include "rotary_input.hpp"

namespace halo {

RotaryInput::RotaryInput(int32_t counts_per_detent, float step_c)
    : counts_per_detent_(counts_per_detent > 0 ? counts_per_detent : 1), step_c_(step_c) {}

float RotaryInput::feed_as5600_raw(uint16_t angle_12bit) {
  const uint16_t masked = angle_12bit & 0x0FFFu;
  if (!as5600_init_) {
    as5600_init_ = true;
    last_as5600_ = masked;
    return 0.0f;
  }
  int32_t delta = static_cast<int32_t>(masked) - static_cast<int32_t>(last_as5600_);
  // Handle 12-bit wrap-around seamlessly across 0 <-> 4095
  if (delta > 2048) delta -= 4096;
  if (delta < -2048) delta += 4096;
  last_as5600_ = masked;

  // Noise deadzone (< 4 LSBs ~ 0.35 deg)
  if (delta > -4 && delta < 4) return 0.0f;

  // 4096 counts / 48 detents per rev => ~85 counts per detent when counts_per_detent==4
  const int32_t threshold = counts_per_detent_ * 21;
  as5600_accum_ += delta;
  int32_t detents = as5600_accum_ / threshold;
  if (detents != 0) {
    as5600_accum_ -= detents * threshold;
    total_detents_ += detents;
    return static_cast<float>(detents) * step_c_;
  }
  return 0.0f;
}

float RotaryInput::feed_hall_quadrature(bool ch_a, bool ch_b) {
  static constexpr int8_t kQuadTable[16] = {
      0, -1, 1, 0,
      1, 0, 0, -1,
      -1, 0, 0, 1,
      0, 1, -1, 0,
  };
  const uint8_t state = static_cast<uint8_t>((ch_a ? 2 : 0) | (ch_b ? 1 : 0));
  if (!hall_init_) {
    hall_init_ = true;
    last_hall_state_ = state;
    return 0.0f;
  }
  const uint8_t idx = static_cast<uint8_t>((last_hall_state_ << 2) | state);
  last_hall_state_ = state;
  hall_accum_ += kQuadTable[idx];

  int32_t detents = hall_accum_ / counts_per_detent_;
  if (detents != 0) {
    hall_accum_ -= detents * counts_per_detent_;
    total_detents_ += detents;
    return static_cast<float>(detents) * step_c_;
  }
  return 0.0f;
}

ProximityWake::ProximityWake(uint16_t wake_threshold, uint32_t sleep_timeout_s)
    : wake_threshold_(wake_threshold), sleep_timeout_s_(sleep_timeout_s) {}

float ProximityWake::update(uint16_t vcnl4040_prox, bool rotary_activity, uint32_t now_s) {
  if (vcnl4040_prox >= wake_threshold_ || rotary_activity) {
    awake_ = true;
    last_activity_s_ = now_s;
    return 0.90f;
  }
  if (awake_ && now_s >= last_activity_s_ && (now_s - last_activity_s_) >= sleep_timeout_s_) {
    awake_ = false;
  }
  return awake_ ? 0.90f : 0.08f;
}

}  // namespace halo
