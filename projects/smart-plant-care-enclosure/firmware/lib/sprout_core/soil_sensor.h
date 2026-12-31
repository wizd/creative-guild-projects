#pragma once

#include <cstddef>
#include <cstdint>

namespace sprout {

static constexpr uint16_t kSoilFaultLowMv = 150;
static constexpr uint16_t kSoilFaultHighMv = 3150;

struct SoilReading {
  uint16_t rawMv = 0;
  float moisturePct = 0.0f;
  bool sensorFault = false;
  const char* faultReason = "OK";
};

uint16_t computeTrimmedMeanMv(const uint16_t* samples, size_t count);
SoilReading evaluateSoilReading(uint16_t rawMv, uint16_t adcDryMv, uint16_t adcWetMv);

}  // namespace sprout
