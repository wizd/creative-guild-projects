#ifndef DAYBREAK_WEATHER_PARSER_H
#define DAYBREAK_WEATHER_PARSER_H

#include "weather_types.h"
#include <stddef.h>
#include <stdint.h>

// Condition mapping helpers
WeatherCondition mapQWeatherCode(int code);
WeatherCondition mapOpenWeatherId(int id, bool isNight = false);

// Localized condition label fallback
const char* conditionDefaultLabel(WeatherCondition cond, bool isChinese);

// Weekday helper from civil date (year, month 1..12, day 1..31) -> 0=Sun..6=Sat
int civilWeekday(int year, int month, int day);

// Format weekday short label ("周四" / "Thu", or "明天"/"后天" for relative offset 1/2 in Chinese)
void formatForecastDayLabel(int year, int month, int day, int dayOffset, bool isChinese, char* out, size_t outSize);

// OpenWeatherMap 2.5 parsers
bool parseOpenWeatherCurrentJson(const char* json, size_t len, WeatherData& out, bool isChinese, int8_t tzOffsetHours);
bool parseOpenWeatherForecastJson(const char* json, size_t len, WeatherData& out, bool isChinese, int8_t tzOffsetHours);

// QWeather V7 parsers (/v7/weather/now and /v7/weather/3d)
bool parseQWeatherNowJson(const char* json, size_t len, WeatherData& out, bool isChinese);
bool parseQWeather3dJson(const char* json, size_t len, WeatherData& out, bool isChinese);

// Offline demo dataset (no WiFi / API key required)
WeatherData buildDemoWeatherData(bool isChinese, const char* cityOverride = nullptr);

// Compute next deep-sleep duration in seconds based on schedule, night quiet hours, failures, and battery
uint32_t computeNextSleepSeconds(
    const AppConfig& cfg,
    const BatteryStatus& batt,
    int8_t currentHour,
    uint8_t consecutiveErrors);

#endif // DAYBREAK_WEATHER_PARSER_H
