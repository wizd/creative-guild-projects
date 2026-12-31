#ifndef DAYBREAK_WEATHER_TYPES_H
#define DAYBREAK_WEATHER_TYPES_H

#include <stdint.h>
#include <stddef.h>
#include "assets/weather_icons.h"

enum WeatherProvider : uint8_t {
  PROVIDER_QWEATHER    = 0, // 和风天气 QWeather V7 API
  PROVIDER_OPENWEATHER = 1, // OpenWeatherMap 2.5 API
  PROVIDER_DEMO        = 2  // 离线演示模式（无 WiFi / 无 API Key 亦可点亮测试）
};

struct ForecastDay {
  char label[16];            // e.g. "明天", "周六", "Fri"
  int16_t tempMin;           // Celsius (integer rounded)
  int16_t tempMax;           // Celsius (integer rounded)
  WeatherCondition condition;
  char desc[24];             // Short text e.g. "多云", "Rain"
};

struct WeatherData {
  bool valid;
  bool isOfflineCache;
  char city[32];             // Display city name e.g. "上海" / "Shanghai"
  char updateTime[32];       // e.g. "周四 12/31 08:30" or "12/31 08:30"
  char currentDesc[24];      // e.g. "多云" / "Partly Cloudy"
  int16_t tempNow;           // Current temperature in Celsius
  int16_t feelsLike;         // Apparent temperature
  int16_t todayMin;          // Today's low
  int16_t todayMax;          // Today's high
  uint8_t humidity;          // 0..100 %
  uint8_t windScale;         // Beaufort scale or m/s rounded
  int8_t  currentHour;       // 0..23 (or -1 if unknown), used for night sleep schedule
  WeatherCondition condition;
  uint8_t forecastCount;     // 0..3
  ForecastDay forecast[3];
};

struct BatteryStatus {
  bool present;              // True if VBAT divider is wired and reading >= 1.0V
  bool charging;             // Optional TP4056 CHRG pin detected active
  bool isLow;                // <= 20%
  bool isCritical;           // <= 5% or <= 3380mV
  uint16_t milliVolts;       // Measured battery voltage in mV
  uint8_t percent;           // 0..100
};

struct AppConfig {
  bool configured;
  char wifiSsid[36];
  char wifiPass[68];
  WeatherProvider provider;
  char apiKey[80];
  char qweatherHost[64];     // e.g. "devapi.qweather.com" or user's custom QWeather API host
  char cityDisplay[32];      // Displayed name e.g. "上海"
  char locationQuery[48];    // QWeather LocationID (e.g. "101020100") or "lon,lat" or OWM city name
  char lang[8];              // "zh" or "en"
  int8_t tzOffsetHours;      // Default +8 (UTC+8)
  uint16_t refreshMinutes;   // Default 30
  bool nightSleepEnabled;    // Skip refreshes during quiet hours to extend battery life
  uint8_t nightStartHour;    // Default 23
  uint8_t nightEndHour;      // Default 7
  bool rotate180;            // False = FPC on left (Phase 1 standard); True = upside down
  bool enableChrgPin;        // False by default unless TP4056 CHRG is wired to GPIO5
  float vbatCalibFactor;     // Default 1.00f
};

#endif // DAYBREAK_WEATHER_TYPES_H
