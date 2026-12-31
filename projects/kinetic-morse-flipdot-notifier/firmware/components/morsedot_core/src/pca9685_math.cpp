#include "morsedot/pca9685_math.hpp"

#include <algorithm>
#include <cmath>

namespace morsedot {

uint8_t pca9685_prescale(uint32_t osc_hz, uint16_t pwm_freq_hz) {
  if (pwm_freq_hz == 0) {
    return 121;
  }
  double val = std::round(static_cast<double>(osc_hz) / (4096.0 * static_cast<double>(pwm_freq_hz))) - 1.0;
  val = std::clamp(val, 3.0, 255.0);
  return static_cast<uint8_t>(val);
}

uint16_t angle_to_pulse_us(float angle_deg, const ServoCal& cal) {
  float a = std::clamp(angle_deg, 0.0f, 180.0f);
  if (cal.invert) {
    a = 180.0f - a;
  }
  uint16_t lo = std::min(cal.min_us, cal.max_us);
  uint16_t hi = std::max(cal.min_us, cal.max_us);
  float us = static_cast<float>(lo) + (a / 180.0f) * static_cast<float>(hi - lo);
  return static_cast<uint16_t>(std::lround(us));
}

uint16_t pulse_us_to_ticks(uint16_t pulse_us, uint16_t pwm_freq_hz) {
  if (pwm_freq_hz == 0) {
    return 0;
  }
  double period_us = 1000000.0 / static_cast<double>(pwm_freq_hz);
  double ticks = std::round((static_cast<double>(pulse_us) / period_us) * 4096.0);
  ticks = std::clamp(ticks, 0.0, static_cast<double>(kPca9685MaxTicks));
  return static_cast<uint16_t>(ticks);
}

uint16_t angle_to_pca_ticks(float angle_deg, const ServoCal& cal, uint16_t pwm_freq_hz) {
  return pulse_us_to_ticks(angle_to_pulse_us(angle_deg, cal), pwm_freq_hz);
}

float ease_servo_angle(float start_deg, float target_deg, float t) {
  float u = std::clamp(t, 0.0f, 1.0f);
  // Smooth cosine ease-in-out
  float eased = 0.5f - 0.5f * std::cos(u * 3.14159265358979323846f);
  return start_deg + (target_deg - start_deg) * eased;
}

}  // namespace morsedot
