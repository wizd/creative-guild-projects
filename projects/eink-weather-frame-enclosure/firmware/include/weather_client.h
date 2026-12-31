#ifndef DAYBREAK_WEATHER_CLIENT_H
#define DAYBREAK_WEATHER_CLIENT_H

#include "weather_types.h"
#include <string>

#ifdef ARDUINO
struct FetchResult {
  bool ok;
  std::string errZh;
  std::string errEn;
};

// Connect WiFi STA (bounded timeout), fetch weather from configured provider, and disconnect radio
FetchResult fetchWeatherOnline(const AppConfig& cfg, WeatherData& outData);
#endif

#endif // DAYBREAK_WEATHER_CLIENT_H
