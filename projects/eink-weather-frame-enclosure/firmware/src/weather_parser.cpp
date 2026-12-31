#include "weather_parser.h"
#include "board_config.h"

#include <ArduinoJson.h>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>

namespace {

void copyStr(char* dst, size_t dstSize, const char* src) {
  if (!dst || dstSize == 0) return;
  if (!src) {
    dst[0] = '\0';
    return;
  }
  std::strncpy(dst, src, dstSize - 1);
  dst[dstSize - 1] = '\0';
}

int16_t roundTemp(double v) {
  return static_cast<int16_t>(std::lround(v));
}

bool parseYmd(const char* s, int& y, int& m, int& d) {
  if (!s || std::strlen(s) < 10) return false;
  return std::sscanf(s, "%d-%d-%d", &y, &m, &d) == 3;
}

const char* weekdayZh(int wday) {
  static const char* NAMES[7] = { "周日", "周一", "周二", "周三", "周四", "周五", "周六" };
  return NAMES[(wday >= 0 && wday < 7) ? wday : 0];
}

const char* weekdayEn(int wday) {
  static const char* NAMES[7] = { "Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat" };
  return NAMES[(wday >= 0 && wday < 7) ? wday : 0];
}

// Convert Unix timestamp + timezone offset (hours) into UTC-shifted tm structure safely
bool epochToLocalTm(int64_t epochSec, int8_t tzOffsetHours, struct tm& outTm) {
  time_t shifted = static_cast<time_t>(epochSec + static_cast<int64_t>(tzOffsetHours) * 3600LL);
#if defined(_WIN32)
  return gmtime_s(&outTm, &shifted) == 0;
#else
  return gmtime_r(&shifted, &outTm) != nullptr;
#endif
}

} // namespace

int civilWeekday(int year, int month, int day) {
  // Sakamoto's algorithm: returns 0 = Sunday .. 6 = Saturday
  static const int t[] = { 0, 3, 2, 5, 0, 3, 5, 1, 4, 6, 2, 4 };
  if (month < 3) year -= 1;
  return (year + year / 4 - year / 100 + year / 400 + t[month - 1] + day) % 7;
}

void formatForecastDayLabel(int year, int month, int day, int dayOffset, bool isChinese, char* out, size_t outSize) {
  int wday = civilWeekday(year, month, day);
  if (isChinese) {
    if (dayOffset == 0) {
      copyStr(out, outSize, "今天");
    } else if (dayOffset == 1) {
      copyStr(out, outSize, "明天");
    } else if (dayOffset == 2) {
      copyStr(out, outSize, "后天");
    } else {
      copyStr(out, outSize, weekdayZh(wday));
    }
  } else {
    copyStr(out, outSize, weekdayEn(wday));
  }
}

WeatherCondition mapQWeatherCode(int code) {
  if (code == 100) return WX_SUNNY;
  if (code == 150) return WX_NIGHT_CLEAR;
  if (code == 101 || code == 102 || code == 103 || code == 151 || code == 152 || code == 153) return WX_PARTLY_CLOUDY;
  if (code == 104 || code == 154) return WX_CLOUDY;
  if (code == 302 || code == 303 || code == 304) return WX_THUNDERSTORM;
  if (code == 300 || code == 301 || code == 305 || code == 306 || code == 309 || code == 314 || code == 350 || code == 399) {
    return WX_LIGHT_RAIN;
  }
  if ((code >= 307 && code <= 318) || code == 351) return WX_HEAVY_RAIN;
  if (code == 404 || code == 405 || code == 406 || code == 456 || code == 313) return WX_SLEET;
  if (code >= 400 && code <= 499) return WX_SNOW;
  if (code >= 500 && code <= 515) return WX_FOG;
  if (code >= 2000 && code <= 2399) return WX_WIND;
  return WX_UNKNOWN;
}

WeatherCondition mapOpenWeatherId(int id, bool isNight) {
  if (id >= 200 && id < 300) return WX_THUNDERSTORM;
  if (id >= 300 && id < 400) return WX_LIGHT_RAIN;
  if (id == 500 || id == 501 || id == 520) return WX_LIGHT_RAIN;
  if (id == 511) return WX_SLEET;
  if (id >= 502 && id < 600) return WX_HEAVY_RAIN;
  if (id == 611 || id == 612 || id == 613 || id == 615 || id == 616) return WX_SLEET;
  if (id >= 600 && id < 700) return WX_SNOW;
  if (id == 771 || id == 781) return WX_WIND;
  if (id >= 700 && id < 800) return WX_FOG;
  if (id == 800) return isNight ? WX_NIGHT_CLEAR : WX_SUNNY;
  if (id == 801 || id == 802) return WX_PARTLY_CLOUDY;
  if (id == 803 || id == 804) return WX_CLOUDY;
  return WX_UNKNOWN;
}

const char* conditionDefaultLabel(WeatherCondition cond, bool isChinese) {
  if (isChinese) {
    switch (cond) {
      case WX_SUNNY:         return "晴";
      case WX_PARTLY_CLOUDY: return "多云";
      case WX_CLOUDY:        return "阴";
      case WX_LIGHT_RAIN:    return "小雨";
      case WX_HEAVY_RAIN:    return "大雨";
      case WX_THUNDERSTORM:  return "雷阵雨";
      case WX_SNOW:          return "雪";
      case WX_SLEET:         return "雨夹雪";
      case WX_FOG:           return "雾霾";
      case WX_WIND:          return "大风";
      case WX_NIGHT_CLEAR:   return "晴夜";
      default:               return "未知";
    }
  }
  switch (cond) {
    case WX_SUNNY:         return "Clear";
    case WX_PARTLY_CLOUDY: return "Cloudy";
    case WX_CLOUDY:        return "Overcast";
    case WX_LIGHT_RAIN:    return "Rain";
    case WX_HEAVY_RAIN:    return "Heavy Rain";
    case WX_THUNDERSTORM:  return "Storm";
    case WX_SNOW:          return "Snow";
    case WX_SLEET:         return "Sleet";
    case WX_FOG:           return "Fog";
    case WX_WIND:          return "Wind";
    case WX_NIGHT_CLEAR:   return "Clear";
    default:               return "Unknown";
  }
}

bool parseQWeatherNowJson(const char* json, size_t len, WeatherData& out, bool isChinese) {
  if (!json || len == 0) return false;

  JsonDocument doc;
  DeserializationError err = deserializeJson(doc, json, len);
  if (err) return false;

  const char* code = doc["code"] | "";
  if (std::strcmp(code, "200") != 0) return false;

  JsonObject now = doc["now"];
  if (now.isNull()) return false;

  out.tempNow = static_cast<int16_t>(std::atoi(now["temp"] | "0"));
  out.feelsLike = static_cast<int16_t>(std::atoi(now["feelsLike"] | now["temp"] | "0"));
  out.humidity = static_cast<uint8_t>(std::atoi(now["humidity"] | "0"));
  out.windScale = static_cast<uint8_t>(std::atoi(now["windScale"] | "0"));

  int iconCode = std::atoi(now["icon"] | "999");
  out.condition = mapQWeatherCode(iconCode);

  const char* text = now["text"] | "";
  if (text[0] != '\0') {
    copyStr(out.currentDesc, sizeof(out.currentDesc), text);
  } else {
    copyStr(out.currentDesc, sizeof(out.currentDesc), conditionDefaultLabel(out.condition, isChinese));
  }

  // Parse ISO-8601 obsTime / updateTime e.g. "2026-12-31T08:30+08:00"
  const char* ts = now["obsTime"] | (doc["updateTime"] | "");
  int y = 0, mo = 0, d = 0, hh = 0, mm = 0;
  if (std::sscanf(ts, "%d-%d-%dT%d:%d", &y, &mo, &d, &hh, &mm) == 5) {
    out.currentHour = static_cast<int8_t>(hh);
    int wday = civilWeekday(y, mo, d);
    if (isChinese) {
      std::snprintf(out.updateTime, sizeof(out.updateTime), "%s %02d/%02d %02d:%02d", weekdayZh(wday), mo, d, hh, mm);
    } else {
      std::snprintf(out.updateTime, sizeof(out.updateTime), "%s %02d/%02d %02d:%02d", weekdayEn(wday), mo, d, hh, mm);
    }
  }

  out.valid = true;
  out.isOfflineCache = false;
  return true;
}

bool parseQWeather3dJson(const char* json, size_t len, WeatherData& out, bool isChinese) {
  if (!json || len == 0) return false;

  JsonDocument doc;
  DeserializationError err = deserializeJson(doc, json, len);
  if (err) return false;

  const char* code = doc["code"] | "";
  if (std::strcmp(code, "200") != 0) return false;

  JsonArray daily = doc["daily"];
  if (daily.isNull() || daily.size() == 0) return false;

  // Day 0 gives today's accurate high/low temperatures
  JsonObject d0 = daily[0];
  out.todayMin = static_cast<int16_t>(std::atoi(d0["tempMin"] | "0"));
  out.todayMax = static_cast<int16_t>(std::atoi(d0["tempMax"] | "0"));

  // Fill 3-day forecast:
  // QWeather /v7/weather/3d returns [Today, Tomorrow, Day+2].
  // If 4+ days are present (e.g. /v7/weather/7d), skip today and show [+1, +2, +3];
  // for standard 3d API, show [今天/Today, 明天/Tomorrow, 后天/Day+2] so all 3 rows are populated!
  size_t startIdx = (daily.size() >= 4) ? 1 : 0;
  uint8_t count = 0;
  for (size_t i = startIdx; i < daily.size() && count < 3; ++i) {
    JsonObject item = daily[i];
    ForecastDay& fd = out.forecast[count];
    fd.tempMin = static_cast<int16_t>(std::atoi(item["tempMin"] | "0"));
    fd.tempMax = static_cast<int16_t>(std::atoi(item["tempMax"] | "0"));
    int iconDay = std::atoi(item["iconDay"] | "999");
    fd.condition = mapQWeatherCode(iconDay);

    const char* textDay = item["textDay"] | "";
    copyStr(fd.desc, sizeof(fd.desc), textDay[0] ? textDay : conditionDefaultLabel(fd.condition, isChinese));

    int y = 0, mo = 0, d = 0;
    if (parseYmd(item["fxDate"] | "", y, mo, d)) {
      formatForecastDayLabel(y, mo, d, static_cast<int>(i), isChinese, fd.label, sizeof(fd.label));
    } else {
      std::snprintf(fd.label, sizeof(fd.label), isChinese ? "第%u天" : "D+%u", static_cast<unsigned>(i));
    }
    ++count;
  }
  out.forecastCount = count;
  return count > 0;
}

bool parseOpenWeatherCurrentJson(const char* json, size_t len, WeatherData& out, bool isChinese, int8_t tzOffsetHours) {
  if (!json || len == 0) return false;

  JsonDocument doc;
  DeserializationError err = deserializeJson(doc, json, len);
  if (err) return false;

  if (doc["main"].isNull()) return false;

  JsonObject mainObj = doc["main"];
  out.tempNow = roundTemp(mainObj["temp"] | 0.0);
  out.feelsLike = roundTemp(mainObj["feels_like"] | (mainObj["temp"] | 0.0));
  out.todayMin = roundTemp(mainObj["temp_min"] | (mainObj["temp"] | 0.0));
  out.todayMax = roundTemp(mainObj["temp_max"] | (mainObj["temp"] | 0.0));
  out.humidity = static_cast<uint8_t>(mainObj["humidity"] | 0);

  double windMs = doc["wind"]["speed"] | 0.0;
  // Approximate Beaufort level from m/s for compact display
  if (windMs < 0.3) out.windScale = 0;
  else if (windMs < 1.6) out.windScale = 1;
  else if (windMs < 3.4) out.windScale = 2;
  else if (windMs < 5.5) out.windScale = 3;
  else if (windMs < 8.0) out.windScale = 4;
  else if (windMs < 10.8) out.windScale = 5;
  else if (windMs < 13.9) out.windScale = 6;
  else out.windScale = 7;

  JsonArray wxArr = doc["weather"];
  if (!wxArr.isNull() && wxArr.size() > 0) {
    int id = wxArr[0]["id"] | 800;
    const char* icon = wxArr[0]["icon"] | "01d";
    bool isNight = (std::strchr(icon, 'n') != nullptr);
    out.condition = mapOpenWeatherId(id, isNight);
    const char* desc = wxArr[0]["description"] | "";
    copyStr(out.currentDesc, sizeof(out.currentDesc), desc[0] ? desc : conditionDefaultLabel(out.condition, isChinese));
  } else {
    out.condition = WX_UNKNOWN;
    copyStr(out.currentDesc, sizeof(out.currentDesc), conditionDefaultLabel(WX_UNKNOWN, isChinese));
  }

  if (out.city[0] == '\0') {
    const char* name = doc["name"] | "";
    if (name[0] != '\0') copyStr(out.city, sizeof(out.city), name);
  }

  int64_t dt = doc["dt"] | 0LL;
  int8_t tzH = tzOffsetHours;
  if (!doc["timezone"].isNull()) {
    int32_t tzSec = doc["timezone"] | 0;
    tzH = static_cast<int8_t>(tzSec / 3600);
  }
  if (dt > 0) {
    struct tm t{};
    if (epochToLocalTm(dt, tzH, t)) {
      out.currentHour = static_cast<int8_t>(t.tm_hour);
      int y = t.tm_year + 1900;
      int mo = t.tm_mon + 1;
      int d = t.tm_mday;
      int wday = civilWeekday(y, mo, d);
      std::snprintf(
          out.updateTime, sizeof(out.updateTime),
          "%s %02d/%02d %02d:%02d",
          isChinese ? weekdayZh(wday) : weekdayEn(wday),
          mo, d, t.tm_hour, t.tm_min);
    }
  }

  out.valid = true;
  out.isOfflineCache = false;
  return true;
}

bool parseOpenWeatherForecastJson(const char* json, size_t len, WeatherData& out, bool isChinese, int8_t tzOffsetHours) {
  if (!json || len == 0) return false;

  JsonDocument doc;
  DeserializationError err = deserializeJson(doc, json, len);
  if (err) return false;

  JsonArray list = doc["list"];
  if (list.isNull() || list.size() == 0) return false;

  int8_t tzH = tzOffsetHours;
  if (!doc["city"]["timezone"].isNull()) {
    tzH = static_cast<int8_t>((doc["city"]["timezone"] | 0) / 3600);
  }

  struct DayBucket {
    int y, m, d;
    int16_t minT;
    int16_t maxT;
    int bestHourDist;
    WeatherCondition repCond;
    char repDesc[24];
  };
  DayBucket buckets[6]{};
  int bucketCount = 0;

  for (JsonObject entry : list) {
    int64_t dt = entry["dt"] | 0LL;
    if (dt <= 0) continue;
    struct tm t{};
    if (!epochToLocalTm(dt, tzH, t)) continue;
    int y = t.tm_year + 1900;
    int mo = t.tm_mon + 1;
    int d = t.tm_mday;

    int idx = -1;
    for (int b = 0; b < bucketCount; ++b) {
      if (buckets[b].y == y && buckets[b].m == mo && buckets[b].d == d) {
        idx = b;
        break;
      }
    }
    if (idx < 0) {
      if (bucketCount >= 6) continue;
      idx = bucketCount++;
      buckets[idx].y = y;
      buckets[idx].m = mo;
      buckets[idx].d = d;
      buckets[idx].minT = 999;
      buckets[idx].maxT = -999;
      buckets[idx].bestHourDist = 99;
      buckets[idx].repCond = WX_UNKNOWN;
      buckets[idx].repDesc[0] = '\0';
    }

    int16_t tMin = roundTemp(entry["main"]["temp_min"] | (entry["main"]["temp"] | 0.0));
    int16_t tMax = roundTemp(entry["main"]["temp_max"] | (entry["main"]["temp"] | 0.0));
    if (tMin < buckets[idx].minT) buckets[idx].minT = tMin;
    if (tMax > buckets[idx].maxT) buckets[idx].maxT = tMax;

    // Pick weather condition closest to midday (12:00) for representative daily icon
    int dist = std::abs(t.tm_hour - 12);
    if (dist < buckets[idx].bestHourDist) {
      buckets[idx].bestHourDist = dist;
      JsonArray wx = entry["weather"];
      if (!wx.isNull() && wx.size() > 0) {
        int id = wx[0]["id"] | 800;
        buckets[idx].repCond = mapOpenWeatherId(id, false);
        const char* desc = wx[0]["description"] | "";
        copyStr(buckets[idx].repDesc, sizeof(buckets[idx].repDesc),
                desc[0] ? desc : conditionDefaultLabel(buckets[idx].repCond, isChinese));
      }
    }
  }

  if (bucketCount == 0) return false;

  // Update today's min/max if bucket 0 matches today
  if (buckets[0].minT < out.todayMin) out.todayMin = buckets[0].minT;
  if (buckets[0].maxT > out.todayMax) out.todayMax = buckets[0].maxT;

  // If 4+ calendar days exist, skip partial today and show next 3 full days (tomorrow, +2, +3)
  int start = (bucketCount >= 4) ? 1 : 0;
  uint8_t count = 0;
  for (int i = start; i < bucketCount && count < 3; ++i) {
    ForecastDay& fd = out.forecast[count];
    fd.tempMin = buckets[i].minT;
    fd.tempMax = buckets[i].maxT;
    fd.condition = buckets[i].repCond;
    copyStr(fd.desc, sizeof(fd.desc),
            buckets[i].repDesc[0] ? buckets[i].repDesc : conditionDefaultLabel(fd.condition, isChinese));
    formatForecastDayLabel(buckets[i].y, buckets[i].m, buckets[i].d, i, isChinese, fd.label, sizeof(fd.label));
    ++count;
  }
  out.forecastCount = count;
  return count > 0;
}

WeatherData buildDemoWeatherData(bool isChinese, const char* cityOverride) {
  WeatherData w{};
  w.valid = true;
  w.isOfflineCache = false;
  w.tempNow = 23;
  w.feelsLike = 24;
  w.todayMin = 16;
  w.todayMax = 25;
  w.humidity = 62;
  w.windScale = 3;
  w.currentHour = 8;
  w.condition = WX_PARTLY_CLOUDY;
  w.forecastCount = 3;

  if (isChinese) {
    copyStr(w.city, sizeof(w.city), (cityOverride && cityOverride[0]) ? cityOverride : "上海");
    copyStr(w.updateTime, sizeof(w.updateTime), "周四 12/31 08:30");
    copyStr(w.currentDesc, sizeof(w.currentDesc), "多云");

    copyStr(w.forecast[0].label, sizeof(w.forecast[0].label), "明天");
    w.forecast[0].tempMin = 14; w.forecast[0].tempMax = 22;
    w.forecast[0].condition = WX_SUNNY;
    copyStr(w.forecast[0].desc, sizeof(w.forecast[0].desc), "晴");

    copyStr(w.forecast[1].label, sizeof(w.forecast[1].label), "后天");
    w.forecast[1].tempMin = 12; w.forecast[1].tempMax = 19;
    w.forecast[1].condition = WX_LIGHT_RAIN;
    copyStr(w.forecast[1].desc, sizeof(w.forecast[1].desc), "小雨");

    copyStr(w.forecast[2].label, sizeof(w.forecast[2].label), "周日");
    w.forecast[2].tempMin = 10; w.forecast[2].tempMax = 17;
    w.forecast[2].condition = WX_THUNDERSTORM;
    copyStr(w.forecast[2].desc, sizeof(w.forecast[2].desc), "雷阵雨");
  } else {
    copyStr(w.city, sizeof(w.city), (cityOverride && cityOverride[0]) ? cityOverride : "Shanghai");
    copyStr(w.updateTime, sizeof(w.updateTime), "Thu 12/31 08:30");
    copyStr(w.currentDesc, sizeof(w.currentDesc), "Partly Cloudy");

    copyStr(w.forecast[0].label, sizeof(w.forecast[0].label), "Fri");
    w.forecast[0].tempMin = 14; w.forecast[0].tempMax = 22;
    w.forecast[0].condition = WX_SUNNY;
    copyStr(w.forecast[0].desc, sizeof(w.forecast[0].desc), "Clear");

    copyStr(w.forecast[1].label, sizeof(w.forecast[1].label), "Sat");
    w.forecast[1].tempMin = 12; w.forecast[1].tempMax = 19;
    w.forecast[1].condition = WX_LIGHT_RAIN;
    copyStr(w.forecast[1].desc, sizeof(w.forecast[1].desc), "Rain");

    copyStr(w.forecast[2].label, sizeof(w.forecast[2].label), "Sun");
    w.forecast[2].tempMin = 10; w.forecast[2].tempMax = 17;
    w.forecast[2].condition = WX_THUNDERSTORM;
    copyStr(w.forecast[2].desc, sizeof(w.forecast[2].desc), "Storm");
  }
  return w;
}

uint32_t computeNextSleepSeconds(
    const AppConfig& cfg,
    const BatteryStatus& batt,
    int8_t currentHour,
    uint8_t consecutiveErrors) {
  // Critical battery overrides everything to protect the LiPo cell from over-discharge
  if (batt.present && batt.isCritical) {
    return static_cast<uint32_t>(CRITICAL_SLEEP_MINUTES) * 60u;
  }

  uint16_t baseMin = cfg.refreshMinutes;
  if (baseMin < MIN_REFRESH_MINUTES) baseMin = DEFAULT_REFRESH_MINUTES;
  if (baseMin > MAX_REFRESH_MINUTES) baseMin = MAX_REFRESH_MINUTES;

  // On transient network failure, retry faster on first 2 attempts, then back off to save battery
  if (consecutiveErrors > 0) {
    if (consecutiveErrors <= 2) {
      return static_cast<uint32_t>(RETRY_BACKOFF_MINUTES) * 60u;
    }
    return static_cast<uint32_t>(baseMin) * 60u;
  }

  // Optional night quiet-hours deep sleep (e.g. 23:00 -> 07:00)
  if (cfg.nightSleepEnabled && currentHour >= 0 && currentHour <= 23) {
    uint8_t s = cfg.nightStartHour % 24;
    uint8_t e = cfg.nightEndHour % 24;
    bool inNight = false;
    uint8_t hoursUntilEnd = 0;

    if (s > e) {
      // Cross-midnight window e.g. 23 -> 07
      if (currentHour >= s) {
        inNight = true;
        hoursUntilEnd = static_cast<uint8_t>((24 - currentHour) + e);
      } else if (currentHour < e) {
        inNight = true;
        hoursUntilEnd = static_cast<uint8_t>(e - currentHour);
      }
    } else if (s < e) {
      if (currentHour >= s && currentHour < e) {
        inNight = true;
        hoursUntilEnd = static_cast<uint8_t>(e - currentHour);
      }
    }

    if (inNight && hoursUntilEnd > 0) {
      uint32_t nightSec = static_cast<uint32_t>(hoursUntilEnd) * 3600u;
      uint32_t baseSec = static_cast<uint32_t>(baseMin) * 60u;
      return (nightSec > baseSec) ? nightSec : baseSec;
    }
  }

  // When battery is low (<=20%), gently double refresh interval (min 60 min) to stretch remaining runtime
  if (batt.present && batt.isLow && baseMin < 60) {
    return 60u * 60u;
  }

  return static_cast<uint32_t>(baseMin) * 60u;
}
