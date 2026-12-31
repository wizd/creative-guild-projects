#ifndef DAYBREAK_BATTERY_H
#define DAYBREAK_BATTERY_H

#include "weather_types.h"

// Pure cross-platform estimator using realistic single-cell LiPo discharge LUT
BatteryStatus batteryEvaluate(uint16_t batteryMilliVolts, bool charging = false);

#ifdef ARDUINO
// Hardware sampler on ESP32-C3 ADC1 (9-sample median filter + divider scaling)
BatteryStatus batteryReadHardware(float calibFactor, bool enableChrgPin);
#endif

#endif // DAYBREAK_BATTERY_H
