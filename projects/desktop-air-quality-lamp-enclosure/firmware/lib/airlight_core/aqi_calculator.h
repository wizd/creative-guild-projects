#pragma once

#include <stdint.h>

namespace airlight {

enum class AqiStandard : uint8_t {
  CN_HJ633 = 0,  // China HJ 633-2012
  US_EPA = 1,    // US EPA (2024 revised PM2.5 + PM10)
};

enum class AqiBand : uint8_t {
  Good = 0,      // 0-50    优 (绿色呼吸灯)
  Moderate = 1,  // 51-100  良 (黄色)
  Light = 2,     // 101-150 轻度 (橙色)
  Medium = 3,    // 151-200 中度 (红色)
  Heavy = 4,     // >200    重度 (紫色闪烁)
};

enum class PrimaryPollutant : uint8_t {
  None = 0,
  PM25 = 1,
  PM10 = 2,
};

struct AqiResult {
  uint16_t aqi = 0;
  uint16_t iaqi_pm25 = 0;
  uint16_t iaqi_pm10 = 0;
  AqiBand band = AqiBand::Good;
  AqiStandard standard = AqiStandard::CN_HJ633;
  PrimaryPollutant primary = PrimaryPollutant::None;
};

uint16_t calcIaqiPm25Cn(float pm25);
uint16_t calcIaqiPm10Cn(float pm10);
uint16_t calcIaqiPm25Us(float pm25);
uint16_t calcIaqiPm10Us(float pm10);

AqiBand classifyAqiBand(uint16_t aqi);
AqiResult calculateAqi(float pm25, float pm10, AqiStandard standard);

const char* standardCode(AqiStandard standard);
const char* bandCode(AqiBand band);
const char* bandLabelZh(AqiBand band);
const char* bandLabelEn(AqiBand band);
const char* pollutantName(PrimaryPollutant primary);

}  // namespace airlight
