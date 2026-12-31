#include "led_mapper.h"

#include <math.h>

namespace airlight {

namespace {

constexpr float kTwoPi = 6.28318530718f;

uint8_t scaleChannel(uint8_t ch, float factor) {
  if (ch == 0 || factor <= 0.0f) return 0;
  float v = static_cast<float>(ch) * factor;
  if (v > 255.0f) v = 255.0f;
  uint8_t linear = static_cast<uint8_t>(lroundf(v));
  if (linear == 0) return 0;
  uint8_t corrected = gammaCorrect(linear);
  // Keep faintest non-zero glow visible during breathing lows.
  return corrected == 0 ? 1 : corrected;
}

Rgb applyScale(Rgb base, float factor) {
  return Rgb{
      scaleChannel(base.r, factor),
      scaleChannel(base.g, factor),
      scaleChannel(base.b, factor),
  };
}

}  // namespace

Rgb baseColorForBand(AqiBand band) {
  switch (band) {
    case AqiBand::Good:     return Rgb{0, 220, 70};    // 绿色呼吸灯
    case AqiBand::Moderate: return Rgb{255, 195, 0};   // 黄色常亮
    case AqiBand::Light:    return Rgb{255, 88, 0};    // 橙色常亮
    case AqiBand::Medium:   return Rgb{255, 20, 10};   // 红色常亮
    case AqiBand::Heavy:    return Rgb{180, 0, 255};   // 紫色闪烁
  }
  return Rgb{0, 220, 70};
}

const char* effectNameForBand(AqiBand band) {
  switch (band) {
    case AqiBand::Good:     return "breathing";
    case AqiBand::Moderate: return "solid";
    case AqiBand::Light:    return "solid";
    case AqiBand::Medium:   return "solid";
    case AqiBand::Heavy:    return "blinking";
  }
  return "solid";
}

uint8_t gammaCorrect(uint8_t linear) {
  if (linear == 0) return 0;
  if (linear == 255) return 255;
  const float norm = static_cast<float>(linear) / 255.0f;
  const float out = powf(norm, 2.2f) * 255.0f;
  return static_cast<uint8_t>(lroundf(out));
}

uint16_t estimateRingCurrentMa(const Rgb pixels[LedFrame::kNumLeds]) {
  // WS2812B typical: ~1 mA idle per LED + ~20 mA per channel at 255.
  uint32_t channel_sum = 0;
  for (size_t i = 0; i < LedFrame::kNumLeds; ++i) {
    channel_sum += pixels[i].r;
    channel_sum += pixels[i].g;
    channel_sum += pixels[i].b;
  }
  const uint32_t led_ma = (channel_sum * 20U + 127U) / 255U;
  return static_cast<uint16_t>(LedFrame::kNumLeds + led_ma);
}

LedFrame renderLedFrame(
    LedSystemState state,
    AqiBand band,
    uint32_t now_ms,
    uint8_t brightness,
    uint16_t max_current_ma) {
  LedFrame frame;
  const float global_bright = static_cast<float>(brightness) / 255.0f;

  if (state == LedSystemState::Off || brightness == 0) {
    frame.base_color = Rgb{0, 0, 0};
    frame.effect = "off";
    frame.est_current_ma = LedFrame::kNumLeds;
    return frame;
  }

  if (state == LedSystemState::Warmup) {
    frame.base_color = Rgb{0, 190, 220};
    frame.effect = "warmup";
    const float head = static_cast<float>(now_ms % 1800UL) / 1800.0f * static_cast<float>(LedFrame::kNumLeds);
    for (size_t i = 0; i < LedFrame::kNumLeds; ++i) {
      float dist = fabsf(static_cast<float>(i) - head);
      if (dist > 6.0f) dist = 12.0f - dist;
      float local = (dist < 3.0f) ? (1.0f - dist / 3.0f) : 0.08f;
      frame.pixels[i] = applyScale(frame.base_color, global_bright * local);
    }
  } else if (state == LedSystemState::WifiPortal) {
    frame.base_color = Rgb{42, 120, 214};
    frame.effect = "portal";
    const uint32_t phase_ms = now_ms % 2000UL;
    float pulse = 0.15f;
    if (phase_ms < 250UL || (phase_ms >= 400UL && phase_ms < 650UL)) {
      pulse = 1.0f;
    }
    const Rgb px = applyScale(frame.base_color, global_bright * pulse);
    for (size_t i = 0; i < LedFrame::kNumLeds; ++i) {
      frame.pixels[i] = px;
    }
  } else if (state == LedSystemState::SensorError) {
    frame.base_color = Rgb{255, 140, 20};
    frame.effect = "sensor_error";
    const bool flip = ((now_ms / 500UL) % 2UL) == 0;
    const Rgb on_px = applyScale(frame.base_color, global_bright * 0.65f);
    const Rgb off_px = Rgb{0, 0, 0};
    for (size_t i = 0; i < LedFrame::kNumLeds; ++i) {
      frame.pixels[i] = ((i % 2 == 0) == flip) ? on_px : off_px;
    }
  } else {
    // Normal AQI mapping
    frame.base_color = baseColorForBand(band);
    frame.effect = effectNameForBand(band);
    float mod = 1.0f;

    if (band == AqiBand::Good) {
      // Smooth 4.0-second green breathing envelope: 0.22 -> 1.00 -> 0.22
      const float phase = static_cast<float>(now_ms % 4000UL) / 4000.0f;
      const float wave = 0.5f - 0.5f * cosf(kTwoPi * phase);
      mod = 0.22f + 0.78f * wave;
    } else if (band == AqiBand::Heavy) {
      // Rhythmic 1.0-second purple alert blink (soft 80ms ramp edges, high contrast)
      const uint32_t t = now_ms % 1000UL;
      if (t < 80UL) {
        mod = 0.08f + 0.92f * (static_cast<float>(t) / 80.0f);
      } else if (t < 420UL) {
        mod = 1.0f;
      } else if (t < 500UL) {
        mod = 1.0f - 0.92f * (static_cast<float>(t - 420UL) / 80.0f);
      } else {
        mod = 0.08f;
      }
    }

    const Rgb px = applyScale(frame.base_color, global_bright * mod);
    for (size_t i = 0; i < LedFrame::kNumLeds; ++i) {
      frame.pixels[i] = px;
    }
  }

  // Enforce software power budget to protect USB-C 5V rail.
  frame.est_current_ma = estimateRingCurrentMa(frame.pixels);
  if (max_current_ma > LedFrame::kNumLeds && frame.est_current_ma > max_current_ma) {
    const float allowed_led_ma = static_cast<float>(max_current_ma - LedFrame::kNumLeds);
    const float actual_led_ma = static_cast<float>(frame.est_current_ma - LedFrame::kNumLeds);
    const float ratio = allowed_led_ma / actual_led_ma;
    for (size_t i = 0; i < LedFrame::kNumLeds; ++i) {
      frame.pixels[i].r = static_cast<uint8_t>(floorf(frame.pixels[i].r * ratio));
      frame.pixels[i].g = static_cast<uint8_t>(floorf(frame.pixels[i].g * ratio));
      frame.pixels[i].b = static_cast<uint8_t>(floorf(frame.pixels[i].b * ratio));
    }
    frame.est_current_ma = estimateRingCurrentMa(frame.pixels);
  }

  return frame;
}

}  // namespace airlight
