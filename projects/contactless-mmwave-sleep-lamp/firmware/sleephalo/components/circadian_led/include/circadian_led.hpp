#pragma once

#include <cstdint>

namespace sleephalo {

enum class LampMode : uint8_t {
  OFF = 0,
  AMBER_MANUAL = 1,
  BREATHING_478 = 2,
  NIGHT_GUARD = 3,
  SUNRISE_ALARM = 4,
};

enum class BreathPhase : uint8_t {
  INHALE = 0,
  HOLD = 1,
  EXHALE = 2,
  COMPLETE = 3,
};

struct BreathingConfig {
  float inhale_sec = 4.0f;
  float hold_sec = 7.0f;
  float exhale_sec = 8.0f;
  uint16_t duration_min = 15;
  float peak_brightness = 0.65f;  // 0..1
  float floor_brightness = 0.06f; // 0..1
};

struct SunriseConfig {
  bool enabled = true;
  uint16_t wake_minute_of_day = 7 * 60;  // 07:00
  uint16_t ramp_minutes = 30;            // 30-min smooth ramp
  float peak_brightness = 0.85f;         // 0..1
};

struct NightlightConfig {
  bool enabled = true;
  float brightness = 0.025f;             // 2.5% ultra-dim 1800K amber footlight
  float fade_in_sec = 1.5f;
};

struct ThermalLimits {
  float derate_start_c = 55.0f;   // Start linear derating above 55°C (PETG safety)
  float cutoff_c = 65.0f;         // Hard LED shutoff at >= 65°C
  float max_led_current_ma = 1150.0f;  // <= 5.75W LED budget on 5V/2A USB-C
};

// Nominal full-scale channel currents matching hardware/kicad/mainboard CN5711 ISET resistors
struct ChannelMaxMa {
  static constexpr float kAmber1800k = 400.0f;  // U3 R7=4.3k
  static constexpr float kWarm4000k = 500.0f;   // U4 R8=3.3k
  static constexpr float kRgbR = 200.0f;        // U5 R9=8.2k
  static constexpr float kRgbG = 150.0f;        // U6 R10=11k
  static constexpr float kRgbB = 120.0f;        // U7 R11=13k
};

struct LedChannels {
  float amber_1800k = 0.0f;  // 0..1 normalized perceptual level
  float warm_4000k = 0.0f;
  float rgb_r = 0.0f;
  float rgb_g = 0.0f;
  float rgb_b = 0.0f;
};

struct LedPwmOutput {
  uint16_t pwm_amber = 0;  // 0..1023 (10-bit @ 25kHz)
  uint16_t pwm_warm = 0;
  uint16_t pwm_r = 0;
  uint16_t pwm_g = 0;
  uint16_t pwm_b = 0;
  float estimated_ma = 0.0f;
  float estimated_watts = 0.0f;
  bool thermal_derated = false;
  bool thermal_cutoff = false;
};

struct BreathingResult {
  BreathPhase phase = BreathPhase::COMPLETE;
  float phase_progress = 0.0f;  // 0..1 within current phase
  LedChannels channels{};
};

/** CIE 1931 lightness-to-linear PWM conversion (0..1 -> 0..1023) for smooth ultra-dim fading. */
uint16_t perceptual_to_pwm10(float level);

/** Compute 4-7-8 (or custom) zero-blue amber breathing guidance frame at elapsed_sec. */
BreathingResult compute_breathing_frame(const BreathingConfig& cfg, float elapsed_sec);

/** Compute ultra-dim 1800K nocturnal footlight frame (strictly 0% blue/4000K). */
LedChannels compute_nightlight_frame(const NightlightConfig& cfg, float active_sec, float fade_out_ratio);

/**
 * Compute 30-minute circadian sunrise alarm frame for progress in [0, 1].
 * 0.00..0.35: deep amber 1800K dawn; 0.35..0.70: warm sunrise orange; 0.70..1.00: 4000K morning daylight.
 */
LedChannels compute_sunrise_frame(const SunriseConfig& cfg, float progress);

/** Compute manual CCT (1800K..4000K) and brightness (0..1) mix. */
LedChannels compute_manual_cct_frame(float brightness, uint16_t cct_kelvin);

/** Apply hardware current budget (<=1150mA) + NTC thermal protection + CIE1931 PWM mapping. */
LedPwmOutput apply_thermal_and_power_budget(const LedChannels& req, float ntc_temp_c, const ThermalLimits& lim = ThermalLimits{});

}  // namespace sleephalo
