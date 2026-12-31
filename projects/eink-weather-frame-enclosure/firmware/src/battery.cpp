#include "battery.h"
#include "board_config.h"

#ifdef ARDUINO
#include <Arduino.h>
#endif

namespace {

// Single-cell 1000mAh LiPo open-circuit/light-load discharge curve (mV -> %)
struct VoltagePoint {
  uint16_t mv;
  uint8_t pct;
};

static const VoltagePoint LIPO_LUT[] = {
  { 4200, 100 },
  { 4120,  92 },
  { 4050,  84 },
  { 3960,  72 },
  { 3870,  58 },
  { 3790,  44 },
  { 3730,  32 },
  { 3670,  22 },
  { 3610,  15 },
  { 3530,  10 },
  { 3450,   5 },
  { 3350,   2 },
  { 3250,   0 },
};

static constexpr size_t LIPO_LUT_LEN = sizeof(LIPO_LUT) / sizeof(LIPO_LUT[0]);

uint8_t voltageToPercent(uint16_t mv) {
  if (mv >= LIPO_LUT[0].mv) return 100;
  if (mv <= LIPO_LUT[LIPO_LUT_LEN - 1].mv) return 0;

  for (size_t i = 0; i + 1 < LIPO_LUT_LEN; ++i) {
    const VoltagePoint& hi = LIPO_LUT[i];
    const VoltagePoint& lo = LIPO_LUT[i + 1];
    if (mv >= lo.mv && mv <= hi.mv) {
      const uint32_t spanMv = hi.mv - lo.mv;
      const uint32_t spanPct = hi.pct - lo.pct;
      const uint32_t delta = mv - lo.mv;
      return static_cast<uint8_t>(lo.pct + (delta * spanPct + spanMv / 2) / spanMv);
    }
  }
  return 0;
}

} // namespace

BatteryStatus batteryEvaluate(uint16_t batteryMilliVolts, bool charging) {
  BatteryStatus st{};
  st.milliVolts = batteryMilliVolts;
  st.charging = charging;

  // If divider is not wired (floating/grounded ADC reads < 1.0V after scaling),
  // gracefully mark battery sensor absent instead of falsely tripping low-battery shutdown.
  if (batteryMilliVolts < VBAT_UNCONNECTED_MV) {
    st.present = false;
    st.percent = 100;
    st.isLow = false;
    st.isCritical = false;
    return st;
  }

  st.present = true;
  st.percent = voltageToPercent(batteryMilliVolts);
  st.isLow = (!charging) && (st.percent <= BATT_LOW_WARN_PCT);
  st.isCritical = (!charging) && (st.percent <= BATT_CRITICAL_PCT || batteryMilliVolts <= BATT_CRITICAL_MV);
  return st;
}

#ifdef ARDUINO
static void sortU16(uint16_t* arr, size_t n) {
  for (size_t i = 1; i < n; ++i) {
    uint16_t key = arr[i];
    size_t j = i;
    while (j > 0 && arr[j - 1] > key) {
      arr[j] = arr[j - 1];
      --j;
    }
    arr[j] = key;
  }
}

BatteryStatus batteryReadHardware(float calibFactor, bool enableChrgPin) {
  analogReadResolution(12);
  analogSetPinAttenuation(PIN_VBAT_ADC, ADC_11db);

  // Throw away first conversion after wakeup, then take 9 samples and pick median
  (void)analogReadMilliVolts(PIN_VBAT_ADC);
  delay(2);

  constexpr size_t N = 9;
  uint16_t samples[N];
  for (size_t i = 0; i < N; ++i) {
    samples[i] = static_cast<uint16_t>(analogReadMilliVolts(PIN_VBAT_ADC));
    delay(2);
  }
  sortU16(samples, N);
  uint16_t pinMv = samples[N / 2];

  float factor = (calibFactor >= 0.7f && calibFactor <= 1.3f) ? calibFactor : 1.0f;
  uint16_t vbatMv = static_cast<uint16_t>(pinMv * VBAT_DIVIDER_RATIO * factor + 0.5f);

  bool charging = false;
  if (enableChrgPin) {
    pinMode(PIN_CHRG_STAT, INPUT_PULLUP);
    delay(1);
    charging = (digitalRead(PIN_CHRG_STAT) == LOW);
  }

  return batteryEvaluate(vbatMv, charging);
}
#endif
