#ifdef ARDUINO

#include <Arduino.h>
#include <Preferences.h>
#include <WiFi.h>
#include <esp_sleep.h>
#include <cstring>

#include "battery.h"
#include "board_config.h"
#include "canvas.h"
#include "config_store.h"
#include "epd_driver.h"
#include "ui_renderer.h"
#include "weather_client.h"
#include "weather_parser.h"
#include "wifi_portal.h"

namespace {

static constexpr uint32_t RTC_STATE_MAGIC = 0xD2960100u;

struct RtcPersistentState {
  uint32_t magic;
  uint32_t bootCount;
  uint8_t  consecutiveErrors;
  bool     hasCachedWeather;
  WeatherData cachedWeather;
};

// Survives ESP32-C3 deep sleep timer wakeups without wearing out NVS flash
RTC_DATA_ATTR RtcPersistentState gRtc;

Canvas296x128 gCanvas;
EpdDriver296  gEpd;

// Double-Reset Detection via NVS (survives external EN/RST hardware button press on Phase 1 enclosure!)
// Only called on manual Reset/Power-On boots — NEVER touches NVS during routine 30-min deep sleep wakeups.
bool checkDoubleResetOrBootButton() {
  pinMode(PIN_BTN_CONFIG, INPUT_PULLUP);
  if (digitalRead(PIN_BTN_CONFIG) == LOW) {
    delay(40);
    if (digitalRead(PIN_BTN_CONFIG) == LOW) {
      return true;
    }
  }

  Preferences drd;
  if (!drd.begin("drd296", false)) {
    return false;
  }
  bool pending = drd.getBool("p", false);
  if (pending) {
    // Second reset detected within window -> enter WiFi AP setup mode!
    drd.putBool("p", false);
    drd.end();
    return true;
  }

  // First manual reset: arm flag and wait briefly so user can press side Reset again to enter AP portal
  drd.putBool("p", true);
  drd.end();

  pinMode(PIN_STATUS_LED, OUTPUT);
  digitalWrite(PIN_STATUS_LED, LOW); // Brief LED blink indicating double-reset window is open
  delay(250);
  digitalWrite(PIN_STATUS_LED, HIGH);

  uint32_t waitEnd = millis() + DOUBLE_RESET_WINDOW_MS;
  while (millis() < waitEnd) {
    if (digitalRead(PIN_BTN_CONFIG) == LOW) {
      Preferences clr;
      if (clr.begin("drd296", false)) {
        clr.putBool("p", false);
        clr.end();
      }
      return true;
    }
    delay(50);
  }

  if (drd.begin("drd296", false)) {
    drd.putBool("p", false);
    drd.end();
  }
  return false;
}

void enterDeepSleep(uint32_t sleepSeconds) {
  if (sleepSeconds < 60) sleepSeconds = 60;

  Serial.printf("[Daybreak-296] Entering deep sleep for %lu s (%.1f min)\n",
                static_cast<unsigned long>(sleepSeconds), sleepSeconds / 60.0f);
  Serial.flush();

  // Ensure LED and WiFi are completely powered down
  pinMode(PIN_STATUS_LED, INPUT);
  WiFi.disconnect(true, false);
  WiFi.mode(WIFI_OFF);

  uint64_t sleepUs = static_cast<uint64_t>(sleepSeconds) * 1000000ULL;
  esp_sleep_enable_timer_wakeup(sleepUs);
  esp_deep_sleep_start();
}

void flushDisplay(const AppConfig& cfg) {
  if (gEpd.begin()) {
    gEpd.display(gCanvas, cfg.rotate180);
    gEpd.hibernate();
  } else {
    Serial.println("[Daybreak-296] Warning: EPD BUSY timeout");
  }
}

} // namespace

void setup() {
  Serial.begin(115200);
  delay(80);

  if (gRtc.magic != RTC_STATE_MAGIC) {
    std::memset(&gRtc, 0, sizeof(gRtc));
    gRtc.magic = RTC_STATE_MAGIC;
  }
  gRtc.bootCount++;

  const esp_sleep_wakeup_cause_t wakeCause = esp_sleep_get_wakeup_cause();
  const bool isTimerWakeup = (wakeCause == ESP_SLEEP_WAKEUP_TIMER);

  Serial.printf("\n[Daybreak-296 v%s] Boot #%lu, wake=%d\n",
                DAYBREAK_FW_VERSION,
                static_cast<unsigned long>(gRtc.bootCount),
                static_cast<int>(wakeCause));

  AppConfig cfg{};
  const bool hasConfig = configLoad(cfg);
  const bool isZh = (std::strncmp(cfg.lang, "en", 2) != 0);

  // 1. Sample LiPo battery voltage first
  const BatteryStatus batt = batteryReadHardware(cfg.vbatCalibFactor, cfg.enableChrgPin);
  Serial.printf("[Battery] present=%d, %u mV, %u%%, low=%d, critical=%d\n",
                batt.present ? 1 : 0,
                static_cast<unsigned>(batt.milliVolts),
                static_cast<unsigned>(batt.percent),
                batt.isLow ? 1 : 0,
                batt.isCritical ? 1 : 0);

  // 2. Manual boot/reset: check for Double-Reset or BOOT button to open Captive Portal
  bool enterPortal = !hasConfig;
  if (!isTimerWakeup && !enterPortal) {
    enterPortal = checkDoubleResetOrBootButton();
  }

  if (enterPortal) {
    Serial.println("[Daybreak-296] Launching WiFi Captive Portal...");
    bool saved = runCaptivePortal(cfg, gCanvas, gEpd);
    if (saved) {
      gRtc.consecutiveErrors = 0;
      gRtc.hasCachedWeather = false;
      delay(200);
      ESP.restart();
    }
    // Portal timed out -> deep sleep to avoid draining LiPo
    enterDeepSleep(static_cast<uint32_t>(cfg.refreshMinutes) * 60u);
  }

  // 3. Critical battery guard (<= 5% or <= 3.38V): show charge prompt and enter 6h protection sleep
  if (batt.present && batt.isCritical) {
    Serial.println("[Daybreak-296] Critical battery! Rendering charge warning.");
    ui::renderLowBatteryScreen(gCanvas, batt, isZh);
    flushDisplay(cfg);
    enterDeepSleep(static_cast<uint32_t>(CRITICAL_SLEEP_MINUTES) * 60u);
  }

  // 4. Fetch fresh weather data (QWeather / OpenWeatherMap / Demo)
  WeatherData weather{};
  FetchResult res = fetchWeatherOnline(cfg, weather);

  if (res.ok && weather.valid) {
    gRtc.consecutiveErrors = 0;
    gRtc.hasCachedWeather = true;
    gRtc.cachedWeather = weather;

    ui::renderWeatherScreen(gCanvas, weather, batt, isZh);
    flushDisplay(cfg);

    uint32_t sleepSec = computeNextSleepSeconds(cfg, batt, weather.currentHour, 0);
    enterDeepSleep(sleepSec);
  }

  // 5. Fetch failed: increment error counter and show either offline cached weather or clean error screen
  if (gRtc.consecutiveErrors < 255) {
    gRtc.consecutiveErrors++;
  }
  Serial.printf("[Daybreak-296] Weather fetch error (#%u): %s\n",
                static_cast<unsigned>(gRtc.consecutiveErrors), res.errEn.c_str());

  uint32_t sleepSec = computeNextSleepSeconds(cfg, batt, -1, gRtc.consecutiveErrors);
  uint16_t retryMin = static_cast<uint16_t>(sleepSec / 60u);

  if (gRtc.hasCachedWeather && gRtc.cachedWeather.valid) {
    WeatherData stale = gRtc.cachedWeather;
    stale.isOfflineCache = true;
    ui::renderWeatherScreen(gCanvas, stale, batt, isZh);
  } else {
    ui::renderErrorScreen(gCanvas, res.errZh.c_str(), res.errEn.c_str(), retryMin, batt, isZh);
  }
  flushDisplay(cfg);
  enterDeepSleep(sleepSec);
}

void loop() {
  // Never reached — device always enters deep sleep at the end of setup()
  delay(1000);
}

#endif // ARDUINO
