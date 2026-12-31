#include "aqi_calculator.h"

#include <math.h>
#include <stddef.h>

namespace airlight {

namespace {

struct Breakpoint {
  float c_lo;
  float c_hi;
  uint16_t i_lo;
  uint16_t i_hi;
};

// China HJ 633-2012 (24h PM2.5 / PM10 breakpoints, used for instant IAQI estimation)
constexpr Breakpoint kCnPm25[] = {
    {0.0f, 35.0f, 0, 50},
    {35.0f, 75.0f, 50, 100},
    {75.0f, 115.0f, 100, 150},
    {115.0f, 150.0f, 150, 200},
    {150.0f, 250.0f, 200, 300},
    {250.0f, 350.0f, 300, 400},
    {350.0f, 500.0f, 400, 500},
};

constexpr Breakpoint kCnPm10[] = {
    {0.0f, 50.0f, 0, 50},
    {50.0f, 150.0f, 50, 100},
    {150.0f, 250.0f, 100, 150},
    {250.0f, 350.0f, 150, 200},
    {350.0f, 420.0f, 200, 300},
    {420.0f, 500.0f, 300, 400},
    {500.0f, 600.0f, 400, 500},
};

// US EPA 2024 Final Rule PM2.5 breakpoints (effective May 6, 2024)
constexpr Breakpoint kUsPm25[] = {
    {0.0f, 9.0f, 0, 50},
    {9.1f, 35.4f, 51, 100},
    {35.5f, 55.4f, 101, 150},
    {55.5f, 125.4f, 151, 200},
    {125.5f, 225.4f, 201, 300},
    {225.5f, 325.4f, 301, 500},
};

// US EPA PM10 breakpoints
constexpr Breakpoint kUsPm10[] = {
    {0.0f, 54.0f, 0, 50},
    {55.0f, 154.0f, 51, 100},
    {155.0f, 254.0f, 101, 150},
    {255.0f, 354.0f, 151, 200},
    {355.0f, 424.0f, 201, 300},
    {425.0f, 504.0f, 301, 400},
    {505.0f, 604.0f, 401, 500},
};

template <size_t N>
uint16_t interpolate(float c, const Breakpoint (&table)[N], bool use_ceil) {
  if (c <= 0.0f) {
    return 0;
  }
  for (size_t i = 0; i < N; ++i) {
    const auto& bp = table[i];
    if (c <= bp.c_hi) {
      if (c <= bp.c_lo) {
        return bp.i_lo;
      }
      const float ratio = (c - bp.c_lo) / (bp.c_hi - bp.c_lo);
      const float raw = ratio * static_cast<float>(bp.i_hi - bp.i_lo) + static_cast<float>(bp.i_lo);
      const long val = use_ceil ? static_cast<long>(ceilf(raw - 1e-5f))
                                : static_cast<long>(lroundf(raw));
      if (val < 0) return 0;
      if (val > 500) return 500;
      return static_cast<uint16_t>(val);
    }
  }
  return 500;
}

}  // namespace

uint16_t calcIaqiPm25Cn(float pm25) {
  return interpolate(pm25, kCnPm25, true);
}

uint16_t calcIaqiPm10Cn(float pm10) {
  return interpolate(pm10, kCnPm10, true);
}

uint16_t calcIaqiPm25Us(float pm25) {
  if (pm25 <= 0.0f) return 0;
  // US EPA truncates PM2.5 to 0.1 ug/m3 before lookup.
  const float truncated = floorf(pm25 * 10.0f + 1e-5f) / 10.0f;
  return interpolate(truncated, kUsPm25, false);
}

uint16_t calcIaqiPm10Us(float pm10) {
  if (pm10 <= 0.0f) return 0;
  // US EPA truncates PM10 to integer ug/m3 before lookup.
  const float truncated = floorf(pm10 + 1e-5f);
  return interpolate(truncated, kUsPm10, false);
}

AqiBand classifyAqiBand(uint16_t aqi) {
  if (aqi <= 50) return AqiBand::Good;
  if (aqi <= 100) return AqiBand::Moderate;
  if (aqi <= 150) return AqiBand::Light;
  if (aqi <= 200) return AqiBand::Medium;
  return AqiBand::Heavy;
}

AqiResult calculateAqi(float pm25, float pm10, AqiStandard standard) {
  AqiResult res;
  res.standard = standard;
  if (standard == AqiStandard::CN_HJ633) {
    res.iaqi_pm25 = calcIaqiPm25Cn(pm25);
    res.iaqi_pm10 = calcIaqiPm10Cn(pm10);
  } else {
    res.iaqi_pm25 = calcIaqiPm25Us(pm25);
    res.iaqi_pm10 = calcIaqiPm10Us(pm10);
  }

  res.aqi = (res.iaqi_pm25 >= res.iaqi_pm10) ? res.iaqi_pm25 : res.iaqi_pm10;
  res.band = classifyAqiBand(res.aqi);

  if (res.aqi <= 50) {
    res.primary = PrimaryPollutant::None;
  } else if (res.iaqi_pm25 >= res.iaqi_pm10) {
    res.primary = PrimaryPollutant::PM25;
  } else {
    res.primary = PrimaryPollutant::PM10;
  }
  return res;
}

const char* standardCode(AqiStandard standard) {
  return standard == AqiStandard::CN_HJ633 ? "cn" : "us";
}

const char* bandCode(AqiBand band) {
  switch (band) {
    case AqiBand::Good:     return "good";
    case AqiBand::Moderate: return "moderate";
    case AqiBand::Light:    return "light";
    case AqiBand::Medium:   return "medium";
    case AqiBand::Heavy:    return "heavy";
  }
  return "good";
}

const char* bandLabelZh(AqiBand band) {
  switch (band) {
    case AqiBand::Good:     return "优";
    case AqiBand::Moderate: return "良";
    case AqiBand::Light:    return "轻度污染";
    case AqiBand::Medium:   return "中度污染";
    case AqiBand::Heavy:    return "重度污染";
  }
  return "优";
}

const char* bandLabelEn(AqiBand band) {
  switch (band) {
    case AqiBand::Good:     return "Good";
    case AqiBand::Moderate: return "Moderate";
    case AqiBand::Light:    return "Unhealthy (Sensitive)";
    case AqiBand::Medium:   return "Unhealthy";
    case AqiBand::Heavy:    return "Very Unhealthy";
  }
  return "Good";
}

const char* pollutantName(PrimaryPollutant primary) {
  switch (primary) {
    case PrimaryPollutant::None: return "None";
    case PrimaryPollutant::PM25: return "PM2.5";
    case PrimaryPollutant::PM10: return "PM10";
  }
  return "None";
}

}  // namespace airlight
