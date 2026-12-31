#include "circadian_led.hpp"

#include <algorithm>
#include <cmath>

namespace sleephalo {

namespace {

constexpr float kPi = 3.14159265358979323846f;

float clamp01(float x) {
  return std::clamp(x, 0.0f, 1.0f);
}

// Smoothstep cubic interpolation
float smoothstep(float edge0, float edge1, float x) {
  float t = clamp01((x - edge0) / (edge1 - edge0));
  return t * t * (3.0f - 2.0f * t);
}

// Convert CIE 1931 perceptual brightness [0,1] to linear duty [0,1]
float cie1931_linear(float L) {
  L = clamp01(L);
  if (L <= 0.0f) return 0.0f;
  // Standard CIE 1931 L* -> Y curve scaled to [0, 1]
  if (L <= 0.08f) {
    return L / 9.03296296f;
  }
  float base = (L + 0.16f) / 1.16f;
  return clamp01(base * base * base);
}

}  // namespace

uint16_t perceptual_to_pwm10(float level) {
  float lin = cie1931_linear(level);
  int val = static_cast<int>(std::lround(lin * 1023.0f));
  if (level > 0.005f && val == 0) {
    // Guarantee minimum 1/1023 pulse so ultra-dim footlight never snaps off prematurely
    val = 1;
  }
  return static_cast<uint16_t>(std::clamp(val, 0, 1023));
}

BreathingResult compute_breathing_frame(const BreathingConfig& cfg, float elapsed_sec) {
  BreathingResult res{};
  float total_sec = static_cast<float>(cfg.duration_min) * 60.0f;
  if (elapsed_sec < 0.0f || total_sec <= 0.0f || elapsed_sec >= total_sec) {
    res.phase = BreathPhase::COMPLETE;
    res.phase_progress = 1.0f;
    return res;
  }

  float inhale = std::max(1.0f, cfg.inhale_sec);
  float hold = std::max(0.0f, cfg.hold_sec);
  float exhale = std::max(1.0f, cfg.exhale_sec);
  float cycle = inhale + hold + exhale;
  float t = std::fmod(elapsed_sec, cycle);

  float env = cfg.floor_brightness;
  if (t < inhale) {
    res.phase = BreathPhase::INHALE;
    res.phase_progress = t / inhale;
    // Gentle cosine rise
    float u = 0.5f * (1.0f - std::cos(kPi * res.phase_progress));
    env = cfg.floor_brightness + (cfg.peak_brightness - cfg.floor_brightness) * u;
  } else if (t < inhale + hold) {
    res.phase = BreathPhase::HOLD;
    res.phase_progress = hold > 0.0f ? (t - inhale) / hold : 1.0f;
    // Calm near-peak plateau with subtle 4% soothing shimmer
    env = cfg.peak_brightness * (0.98f + 0.02f * std::cos(2.0f * kPi * res.phase_progress));
  } else {
    res.phase = BreathPhase::EXHALE;
    res.phase_progress = (t - inhale - hold) / exhale;
    // Soft cosine release back to floor
    float u = 0.5f * (1.0f + std::cos(kPi * res.phase_progress));
    env = cfg.floor_brightness + (cfg.peak_brightness - cfg.floor_brightness) * u;
  }

  // Final 60s master fade-out into sleep
  float remaining = total_sec - elapsed_sec;
  if (remaining < 60.0f) {
    env *= clamp01(remaining / 60.0f);
  }

  // Strictly zero blue & zero 4000K in sleep breathing mode
  res.channels.amber_1800k = clamp01(env);
  res.channels.rgb_r = clamp01(env * 0.45f);
  res.channels.rgb_g = clamp01(env * 0.09f);
  res.channels.rgb_b = 0.0f;
  res.channels.warm_4000k = 0.0f;
  return res;
}

LedChannels compute_nightlight_frame(const NightlightConfig& cfg, float active_sec, float fade_out_ratio) {
  LedChannels ch{};
  if (!cfg.enabled || active_sec < 0.0f || fade_out_ratio <= 0.0f) return ch;
  float fade_in = cfg.fade_in_sec > 0.0f ? clamp01(active_sec / cfg.fade_in_sec) : 1.0f;
  float lvl = clamp01(cfg.brightness) * fade_in * clamp01(fade_out_ratio);
  // Pure 1800K ultra-dim amber only — 0% blue to protect melatonin
  ch.amber_1800k = lvl;
  ch.warm_4000k = 0.0f;
  ch.rgb_r = 0.0f;
  ch.rgb_g = 0.0f;
  ch.rgb_b = 0.0f;
  return ch;
}

LedChannels compute_sunrise_frame(const SunriseConfig& cfg, float progress) {
  LedChannels ch{};
  float p = clamp01(progress);
  if (!cfg.enabled || p <= 0.0f) return ch;
  float peak = clamp01(cfg.peak_brightness);

  // Stage 1 (0..0.40): Deep red/amber dawn horizon
  float dawn = smoothstep(0.0f, 0.45f, p);
  // Stage 2 (0.30..0.75): Golden sunrise warmth
  float golden = smoothstep(0.28f, 0.78f, p);
  // Stage 3 (0.55..1.00): 4000K circadian morning wake light
  float daylight = smoothstep(0.50f, 1.0f, p);

  ch.amber_1800k = clamp01(peak * (0.15f * dawn + 0.55f * golden + 0.10f * daylight));
  ch.warm_4000k = clamp01(peak * (0.90f * daylight));
  ch.rgb_r = clamp01(peak * (0.35f * dawn * (1.0f - 0.5f * daylight)));
  ch.rgb_g = clamp01(peak * (0.22f * golden));
  ch.rgb_b = clamp01(peak * (0.10f * daylight));
  return ch;
}

LedChannels compute_manual_cct_frame(float brightness, uint16_t cct_kelvin) {
  LedChannels ch{};
  float b = clamp01(brightness);
  if (b <= 0.0f) return ch;
  float cct = static_cast<float>(std::clamp<uint16_t>(cct_kelvin, 1800, 4000));
  float t = (cct - 1800.0f) / (4000.0f - 1800.0f);  // 0 = 1800K, 1 = 4000K

  ch.amber_1800k = b * (1.0f - 0.85f * t);
  ch.warm_4000k = b * t;
  ch.rgb_r = b * 0.25f * (1.0f - t);
  ch.rgb_g = b * 0.06f * (1.0f - t);
  ch.rgb_b = 0.0f;  // Zero blue in manual bedside mode
  return ch;
}

LedPwmOutput apply_thermal_and_power_budget(const LedChannels& req, float ntc_temp_c, const ThermalLimits& lim) {
  LedPwmOutput out{};
  if (ntc_temp_c >= lim.cutoff_c) {
    out.thermal_cutoff = true;
    out.thermal_derated = true;
    return out;
  }

  float thermal_scale = 1.0f;
  if (ntc_temp_c > lim.derate_start_c) {
    thermal_scale = clamp01((lim.cutoff_c - ntc_temp_c) / (lim.cutoff_c - lim.derate_start_c));
    out.thermal_derated = true;
  }

  // Convert perceptual requests to linear duty cycles
  float lin_a = cie1931_linear(req.amber_1800k) * thermal_scale;
  float lin_w = cie1931_linear(req.warm_4000k) * thermal_scale;
  float lin_r = cie1931_linear(req.rgb_r) * thermal_scale;
  float lin_g = cie1931_linear(req.rgb_g) * thermal_scale;
  float lin_b = cie1931_linear(req.rgb_b) * thermal_scale;

  float total_ma = lin_a * ChannelMaxMa::kAmber1800k +
                   lin_w * ChannelMaxMa::kWarm4000k +
                   lin_r * ChannelMaxMa::kRgbR +
                   lin_g * ChannelMaxMa::kRgbG +
                   lin_b * ChannelMaxMa::kRgbB;

  if (total_ma > lim.max_led_current_ma && total_ma > 0.0f) {
    float pwr_scale = lim.max_led_current_ma / total_ma;
    lin_a *= pwr_scale;
    lin_w *= pwr_scale;
    lin_r *= pwr_scale;
    lin_g *= pwr_scale;
    lin_b *= pwr_scale;
    total_ma = lim.max_led_current_ma;
  }

  auto to_pwm = [](float lin, float req_val) -> uint16_t {
    int v = static_cast<int>(std::lround(clamp01(lin) * 1023.0f));
    if (req_val > 0.005f && lin > 0.0f && v == 0) v = 1;
    return static_cast<uint16_t>(std::clamp(v, 0, 1023));
  };

  out.pwm_amber = to_pwm(lin_a, req.amber_1800k);
  out.pwm_warm = to_pwm(lin_w, req.warm_4000k);
  out.pwm_r = to_pwm(lin_r, req.rgb_r);
  out.pwm_g = to_pwm(lin_g, req.rgb_g);
  out.pwm_b = to_pwm(lin_b, req.rgb_b);
  out.estimated_ma = std::round(total_ma * 10.0f) / 10.0f;
  out.estimated_watts = std::round((total_ma * 5.0f / 1000.0f) * 100.0f) / 100.0f;
  return out;
}

}  // namespace sleephalo
