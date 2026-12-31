#pragma once

#include <cstdint>

#include "morsedot/types.hpp"

namespace morsedot {

constexpr uint32_t kPca9685OscHz = 25000000U;
constexpr uint16_t kServoPwmFreqHz = 50U;
constexpr uint16_t kPca9685MaxTicks = 4095U;

// Computes PCA9685 PRE_SCALE register value: round(osc / (4096 * freq)) - 1.
uint8_t pca9685_prescale(uint32_t osc_hz, uint16_t pwm_freq_hz);

// Converts servo angle [0..180] deg into pulse width [min_us..max_us] microseconds.
uint16_t angle_to_pulse_us(float angle_deg, const ServoCal& cal);

// Converts pulse width in microseconds into 12-bit PCA9685 OFF tick count [0..4095].
uint16_t pulse_us_to_ticks(uint16_t pulse_us, uint16_t pwm_freq_hz = kServoPwmFreqHz);

// Direct angle -> PCA9685 12-bit tick conversion.
uint16_t angle_to_pca_ticks(float angle_deg, const ServoCal& cal, uint16_t pwm_freq_hz = kServoPwmFreqHz);

// Smooth cosine-eased interpolation (0 <= t <= 1) matching Phase 1 motion curve.
float ease_servo_angle(float start_deg, float target_deg, float t);

}  // namespace morsedot
