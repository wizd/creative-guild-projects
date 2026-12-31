#ifndef DAYBREAK_UI_RENDERER_H
#define DAYBREAK_UI_RENDERER_H

#include "canvas.h"
#include "weather_types.h"

namespace ui {

// 1. Primary weather dashboard (current temp/icon + 3-day forecast + city/time + battery/low-batt)
void renderWeatherScreen(
    Canvas296x128& cv,
    const WeatherData& data,
    const BatteryStatus& batt,
    bool isChinese);

// 2. Critical low battery full-screen warning (<=5%)
void renderLowBatteryScreen(
    Canvas296x128& cv,
    const BatteryStatus& batt,
    bool isChinese);

// 3. First-time / Re-config WiFi Captive Portal instruction screen
void renderPortalScreen(
    Canvas296x128& cv,
    const char* apSsid,
    const char* apIp,
    bool isChinese);

// 4. Phase 1 enclosure assembly alignment test pattern (full 4-edge red border + crosshair + FPC marker)
void renderAlignmentScreen(Canvas296x128& cv);

// 5. Network / API error screen (when no valid weather data is available yet)
void renderErrorScreen(
    Canvas296x128& cv,
    const char* reasonZh,
    const char* reasonEn,
    uint16_t retryMinutes,
    const BatteryStatus& batt,
    bool isChinese);

} // namespace ui

#endif // DAYBREAK_UI_RENDERER_H
