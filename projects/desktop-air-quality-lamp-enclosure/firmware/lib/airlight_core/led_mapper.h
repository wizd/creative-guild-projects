#pragma once

#include <stddef.h>
#include <stdint.h>

#include "aqi_calculator.h"

namespace airlight {

struct Rgb {
  uint8_t r = 0;
  uint8_t g = 0;
  uint8_t b = 0;
};

enum class LedSystemState : uint8_t {
  NormalAqi = 0,
  Warmup = 1,
  WifiPortal = 2,
  SensorError = 3,
  Off = 4,
};

struct LedFrame {
  static constexpr size_t kNumLeds = 12;
  Rgb pixels[kNumLeds] = {};
  Rgb base_color = {};
  const char* effect = "solid";
  uint16_t est_current_ma = 0;
};

Rgb baseColorForBand(AqiBand band);
const char* effectNameForBand(AqiBand band);
uint8_t gammaCorrect(uint8_t linear);
uint16_t estimateRingCurrentMa(const Rgb pixels[LedFrame::kNumLeds]);

LedFrame renderLedFrame(
    LedSystemState state,
    AqiBand band,
    uint32_t now_ms,
    uint8_t brightness,
    uint16_t max_current_ma = 400);

}  // namespace airlight
