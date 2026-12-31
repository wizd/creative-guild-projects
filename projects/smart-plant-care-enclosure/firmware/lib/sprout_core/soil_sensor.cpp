#include "soil_sensor.h"

#include <algorithm>
#include <array>

namespace sprout {

uint16_t computeTrimmedMeanMv(const uint16_t* samples, size_t count) {
  if (!samples || count == 0) {
    return 0;
  }
  constexpr size_t kMaxSamples = 32;
  const size_t n = std::min(count, kMaxSamples);
  std::array<uint16_t, kMaxSamples> buf{};
  for (size_t i = 0; i < n; ++i) {
    buf[i] = samples[i];
  }
  std::sort(buf.begin(), buf.begin() + static_cast<std::ptrdiff_t>(n));

  const size_t trim = n >= 4 ? (n / 4) : 0;
  uint32_t sum = 0;
  size_t kept = 0;
  for (size_t i = trim; i < n - trim; ++i) {
    sum += buf[i];
    ++kept;
  }
  if (kept == 0) {
    return buf[n / 2];
  }
  return static_cast<uint16_t>((sum + kept / 2) / kept);
}

SoilReading evaluateSoilReading(uint16_t rawMv, uint16_t adcDryMv, uint16_t adcWetMv) {
  SoilReading out{};
  out.rawMv = rawMv;

  if (rawMv < kSoilFaultLowMv) {
    out.sensorFault = true;
    out.faultReason = "SHORT_TO_GND";
    out.moisturePct = 0.0f;
    return out;
  }
  if (rawMv > kSoilFaultHighMv) {
    out.sensorFault = true;
    out.faultReason = "OPEN_CIRCUIT";
    out.moisturePct = 0.0f;
    return out;
  }
  if (adcDryMv <= adcWetMv) {
    out.sensorFault = true;
    out.faultReason = "BAD_CALIBRATION";
    out.moisturePct = 0.0f;
    return out;
  }

  const float span = static_cast<float>(adcDryMv - adcWetMv);
  const float pct = (static_cast<float>(adcDryMv) - static_cast<float>(rawMv)) * 100.0f / span;
  out.moisturePct = (pct < 0.0f) ? 0.0f : ((pct > 100.0f) ? 100.0f : pct);
  out.sensorFault = false;
  out.faultReason = "OK";
  return out;
}

}  // namespace sprout
