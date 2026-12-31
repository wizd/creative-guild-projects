#include "config_store.h"
#include "board_config.h"
#include <cstring>

#ifdef ARDUINO
#include <Preferences.h>
#endif

namespace {
void safeCopy(char* dst, size_t n, const char* src) {
  if (!dst || n == 0) return;
  if (!src) {
    dst[0] = '\0';
    return;
  }
  std::strncpy(dst, src, n - 1);
  dst[n - 1] = '\0';
}
} // namespace

void configSetDefaults(AppConfig& cfg) {
  std::memset(&cfg, 0, sizeof(cfg));
  cfg.configured = false;
  cfg.provider = PROVIDER_QWEATHER;
  safeCopy(cfg.qweatherHost, sizeof(cfg.qweatherHost), "devapi.qweather.com");
  safeCopy(cfg.cityDisplay, sizeof(cfg.cityDisplay), "上海");
  safeCopy(cfg.locationQuery, sizeof(cfg.locationQuery), "101020100");
  safeCopy(cfg.lang, sizeof(cfg.lang), "zh");
  cfg.tzOffsetHours = 8;
  cfg.refreshMinutes = DEFAULT_REFRESH_MINUTES;
  cfg.nightSleepEnabled = false;
  cfg.nightStartHour = 23;
  cfg.nightEndHour = 7;
  cfg.rotate180 = false;
  cfg.enableChrgPin = false;
  cfg.vbatCalibFactor = 1.00f;
}

#ifdef ARDUINO
static constexpr const char* NVS_NS = "daybreak296";

bool configLoad(AppConfig& cfg) {
  configSetDefaults(cfg);
  Preferences prefs;
  if (!prefs.begin(NVS_NS, true)) {
    return false;
  }

  cfg.configured = prefs.getBool("cfg", false);
  prefs.getString("ssid", cfg.wifiSsid, sizeof(cfg.wifiSsid));
  prefs.getString("pass", cfg.wifiPass, sizeof(cfg.wifiPass));
  cfg.provider = static_cast<WeatherProvider>(prefs.getUChar("prov", static_cast<uint8_t>(PROVIDER_QWEATHER)));
  prefs.getString("key", cfg.apiKey, sizeof(cfg.apiKey));
  prefs.getString("qhost", cfg.qweatherHost, sizeof(cfg.qweatherHost));
  prefs.getString("city", cfg.cityDisplay, sizeof(cfg.cityDisplay));
  prefs.getString("loc", cfg.locationQuery, sizeof(cfg.locationQuery));
  prefs.getString("lang", cfg.lang, sizeof(cfg.lang));
  cfg.tzOffsetHours = prefs.getChar("tz", 8);
  cfg.refreshMinutes = prefs.getUShort("refm", DEFAULT_REFRESH_MINUTES);
  cfg.nightSleepEnabled = prefs.getBool("nslp", false);
  cfg.nightStartHour = prefs.getUChar("nstart", 23);
  cfg.nightEndHour = prefs.getUChar("nend", 7);
  cfg.rotate180 = prefs.getBool("rot180", false);
  cfg.enableChrgPin = prefs.getBool("chrg", false);
  cfg.vbatCalibFactor = prefs.getFloat("vcal", 1.00f);

  prefs.end();

  if (cfg.qweatherHost[0] == '\0') {
    safeCopy(cfg.qweatherHost, sizeof(cfg.qweatherHost), "devapi.qweather.com");
  }
  if (cfg.lang[0] == '\0') {
    safeCopy(cfg.lang, sizeof(cfg.lang), "zh");
  }
  if (cfg.refreshMinutes < MIN_REFRESH_MINUTES || cfg.refreshMinutes > MAX_REFRESH_MINUTES) {
    cfg.refreshMinutes = DEFAULT_REFRESH_MINUTES;
  }
  if (cfg.vbatCalibFactor < 0.7f || cfg.vbatCalibFactor > 1.3f) {
    cfg.vbatCalibFactor = 1.00f;
  }
  return cfg.configured;
}

bool configSave(const AppConfig& cfg) {
  Preferences prefs;
  if (!prefs.begin(NVS_NS, false)) {
    return false;
  }

  prefs.putBool("cfg", cfg.configured);
  prefs.putString("ssid", cfg.wifiSsid);
  prefs.putString("pass", cfg.wifiPass);
  prefs.putUChar("prov", static_cast<uint8_t>(cfg.provider));
  prefs.putString("key", cfg.apiKey);
  prefs.putString("qhost", cfg.qweatherHost);
  prefs.putString("city", cfg.cityDisplay);
  prefs.putString("loc", cfg.locationQuery);
  prefs.putString("lang", cfg.lang);
  prefs.putChar("tz", cfg.tzOffsetHours);
  prefs.putUShort("refm", cfg.refreshMinutes);
  prefs.putBool("nslp", cfg.nightSleepEnabled);
  prefs.putUChar("nstart", cfg.nightStartHour);
  prefs.putUChar("nend", cfg.nightEndHour);
  prefs.putBool("rot180", cfg.rotate180);
  prefs.putBool("chrg", cfg.enableChrgPin);
  prefs.putFloat("vcal", cfg.vbatCalibFactor);

  prefs.end();
  return true;
}

void configFactoryReset() {
  Preferences prefs;
  if (prefs.begin(NVS_NS, false)) {
    prefs.clear();
    prefs.end();
  }
}
#endif
