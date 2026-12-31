#include <Arduino.h>
#include <DHT.h>
#include <cmath>
#include <cstring>

#include "config_model.h"
#include "nvs_store.h"
#include "oled_display.h"
#include "pins.h"
#include "pump_controller.h"
#include "soil_sensor.h"
#include "telemetry_client.h"
#include "telemetry_format.h"
#include "web_server.h"
#include "wifi_manager.h"

#ifndef SPROUT_FW_VERSION
#define SPROUT_FW_VERSION "2.0.0"
#endif

namespace {

constexpr size_t kAdcBurstSamples = 16;
constexpr uint32_t kBtnFactoryResetMs = 5000UL;
constexpr uint32_t kOledRefreshIdleMs = 2000UL;
constexpr uint32_t kOledRefreshActiveMs = 500UL;

sprout::DeviceConfig gCfg = sprout::makeDefaultConfig();
sprout::NvsStore gNvs;
sprout::PumpController gPump(gCfg);
sprout::OledDisplay gOled;
sprout::WifiManager gWifi;
sprout::TelemetryClient gTelemetry;
sprout::SproutWebServer gWeb;
DHT gDht(sprout::pins::kDht22Data, DHT22);

sprout::SoilReading gLastSoil{};
float gLastTempC = 0.0f;
float gLastHumPct = 0.0f;
bool gDhtValid = false;

uint32_t gLastSampleMs = 0;
uint32_t gLastReportMs = 0;
uint32_t gLastOledMs = 0;
bool gLastPumpPinState = false;
bool gLastLockoutState = false;
bool gRebootPending = false;
uint32_t gRebootAtMs = 0;

bool gBtnDown = false;
uint32_t gBtnDownMs = 0;
bool gBtnLongHandled = false;

bool readWaterLevelLow() {
  if (!gCfg.useWaterLevelSwitch) {
    return false;
  }
  return digitalRead(sprout::pins::kWaterLevelSw) == LOW;
}

void setPumpOutput(bool on) {
  digitalWrite(sprout::pins::kPumpCtrl, on ? HIGH : LOW);
  gLastPumpPinState = on;
}

sprout::TelemetrySnapshot buildSnapshot(uint32_t nowMs) {
  sprout::TelemetrySnapshot snap{};
  snap.deviceId = gWifi.deviceId();
  snap.deviceName = gCfg.deviceName;
  snap.ipAddr = gWifi.ipString();
  snap.soil = gLastSoil;
  snap.tempC = gLastTempC;
  snap.humidityPct = gLastHumPct;
  snap.dhtValid = gDhtValid;
  snap.pump = gPump.status(nowMs);
  snap.uptimeSec = nowMs / 1000UL;
  snap.wifiRssi = gWifi.rssi();
  snap.freeHeap = ESP.getFreeHeap();
  snap.wifiConnected = gWifi.isConnected();
  snap.apMode = gWifi.isApActive();
  snap.mqttConnected = gTelemetry.isMqttConnected();
  return snap;
}

void performSensorSample(uint32_t nowMs, bool allowAutoWater) {
  uint16_t rawSamples[kAdcBurstSamples];
  for (size_t i = 0; i < kAdcBurstSamples; ++i) {
    rawSamples[i] = static_cast<uint16_t>(analogReadMilliVolts(sprout::pins::kSoilAdc));
    delay(2);
  }
  const uint16_t avgMv = sprout::computeTrimmedMeanMv(rawSamples, kAdcBurstSamples);
  gLastSoil = sprout::evaluateSoilReading(avgMv, gCfg.adcDryMv, gCfg.adcWetMv);

  const float t = gDht.readTemperature();
  const float h = gDht.readHumidity();
  if (!std::isnan(t) && !std::isnan(h) && t > -40.0f && t < 85.0f && h >= 0.0f && h <= 100.0f) {
    gLastTempC = t;
    gLastHumPct = h;
    gDhtValid = true;
  } else {
    gDhtValid = false;
  }

  gLastSampleMs = nowMs;
  if (allowAutoWater) {
    gPump.onSoilSample(gLastSoil, readWaterLevelLow(), nowMs, gWifi.currentEpochSec());
  }
}

void handleUserButton(uint32_t nowMs) {
  const bool pressed = (digitalRead(sprout::pins::kUserBtn) == LOW);
  if (pressed && !gBtnDown) {
    gBtnDown = true;
    gBtnDownMs = nowMs;
    gBtnLongHandled = false;
  } else if (pressed && gBtnDown && !gBtnLongHandled && (nowMs - gBtnDownMs) >= kBtnFactoryResetMs) {
    gBtnLongHandled = true;
    gPump.stop(nowMs, gWifi.currentEpochSec());
    setPumpOutput(false);
    gNvs.factoryReset();
    gCfg = sprout::makeDefaultConfig();
    gPump.updateConfig(gCfg);
    gWifi.applyConfig(gCfg);
    gTelemetry.applyConfig(gCfg);
    Serial.println("[Sprout80] Factory reset triggered via button");
  } else if (!pressed && gBtnDown) {
    const uint32_t heldMs = nowMs - gBtnDownMs;
    gBtnDown = false;
    if (!gBtnLongHandled && heldMs >= 40UL) {
      if (gPump.isPumpOn()) {
        gPump.stop(nowMs, gWifi.currentEpochSec());
      } else if (gPump.isLockedOut()) {
        gPump.resetLockout(nowMs);
      } else {
        gPump.startManual(gCfg.pumpDurationSec, nowMs, gWifi.currentEpochSec(),
                          readWaterLevelLow());
      }
    }
  }
}

void updateStatusLed(uint32_t nowMs) {
  bool ledOn = false;
  if (gPump.isLockedOut()) {
    ledOn = ((nowMs / 150UL) % 2UL) == 0;  // Fast blink alert
  } else if (gPump.isPumpOn()) {
    ledOn = true;  // Solid ON while watering
  } else {
    ledOn = (nowMs % 3000UL) < 80UL;  // Gentle heartbeat
  }
  // GPIO8 status LED is active-LOW
  digitalWrite(sprout::pins::kStatusLed, ledOn ? LOW : HIGH);
}

void publishTelemetryNow(uint32_t nowMs) {
  if (!gWifi.isConnected()) {
    return;
  }
  const auto snap = buildSnapshot(nowMs);
  gTelemetry.publishMqttState(snap);
  gTelemetry.pushHttpTelemetry(snap);
  gLastReportMs = nowMs;
}

}  // namespace

void setup() {
  // Safety first: force pump MOSFET gate LOW immediately on reset.
  pinMode(sprout::pins::kPumpCtrl, OUTPUT);
  digitalWrite(sprout::pins::kPumpCtrl, LOW);

  pinMode(sprout::pins::kStatusLed, OUTPUT);
  digitalWrite(sprout::pins::kStatusLed, HIGH);
  pinMode(sprout::pins::kUserBtn, INPUT_PULLUP);
  pinMode(sprout::pins::kWaterLevelSw, INPUT_PULLUP);

  Serial.begin(115200);
  delay(200);
  Serial.printf("\n[Sprout80] Booting firmware v%s\n", SPROUT_FW_VERSION);

  analogReadResolution(12);
  analogSetPinAttenuation(sprout::pins::kSoilAdc, ADC_11db);

  if (!gNvs.load(gCfg)) {
    Serial.println("[Sprout80] No valid NVS config; writing defaults");
    gNvs.save(gCfg);
  }
  gPump.updateConfig(gCfg);
  gPump.restoreLastWateredEpoch(gNvs.loadLastWateredEpoch());

  gDht.begin();
  if (gOled.begin()) {
    gOled.renderSplash(SPROUT_FW_VERSION);
  }

  gWifi.begin(gCfg);
  gTelemetry.begin(gCfg, gWifi.deviceId(), [](sprout::RemoteAction act, uint32_t dur) {
    const uint32_t nowMs = millis();
    if (act == sprout::RemoteAction::kWater) {
      gPump.startManual(dur, nowMs, gWifi.currentEpochSec(), readWaterLevelLow());
    } else if (act == sprout::RemoteAction::kStop) {
      gPump.stop(nowMs, gWifi.currentEpochSec());
    } else if (act == sprout::RemoteAction::kResetLockout) {
      gPump.resetLockout(nowMs);
    }
  });

  sprout::WebServerHooks hooks{};
  hooks.getStatus = []() { return buildSnapshot(millis()); };
  hooks.getConfig = []() -> const sprout::DeviceConfig& { return gCfg; };
  hooks.saveConfig = [](const sprout::DeviceConfig& next) {
    const bool wifiChanged =
        (std::strcmp(gCfg.wifiSsid, next.wifiSsid) != 0) ||
        (std::strcmp(gCfg.wifiPass, next.wifiPass) != 0) ||
        (std::strcmp(gCfg.mdnsHost, next.mdnsHost) != 0);
    if (!gNvs.save(next)) {
      return false;
    }
    gCfg = next;
    gPump.updateConfig(gCfg);
    gTelemetry.applyConfig(gCfg);
    if (wifiChanged) {
      gWifi.applyConfig(gCfg);
    }
    return true;
  };
  hooks.startManualWater = [](uint32_t dur) {
    return gPump.startManual(dur, millis(), gWifi.currentEpochSec(), readWaterLevelLow());
  };
  hooks.stopPump = []() { gPump.stop(millis(), gWifi.currentEpochSec()); };
  hooks.resetLockout = []() { return gPump.resetLockout(millis()); };
  hooks.sampleNow = []() {
    const uint32_t nowMs = millis();
    performSensorSample(nowMs, false);
    return buildSnapshot(nowMs);
  };
  hooks.factoryReset = []() {
    gNvs.factoryReset();
    gCfg = sprout::makeDefaultConfig();
    gNvs.save(gCfg);
    gPump.updateConfig(gCfg);
    gWifi.applyConfig(gCfg);
    gTelemetry.applyConfig(gCfg);
    return gCfg;
  };
  hooks.scheduleReboot = []() {
    gRebootPending = true;
    gRebootAtMs = millis() + 800UL;
  };
  gWeb.begin(hooks);

  performSensorSample(millis(), false);
}

void loop() {
  const uint32_t nowMs = millis();
  const bool waterLow = readWaterLevelLow();

  // 1. Deterministic pump safety tick (enforces hard 60s continuous dry-run cutoff)
  const bool desiredPump = gPump.tick(nowMs, gWifi.currentEpochSec(), waterLow);
  if (desiredPump != gLastPumpPinState) {
    setPumpOutput(desiredPump);
    publishTelemetryNow(nowMs);
  }

  if (gPump.consumeWateredEvent()) {
    const uint64_t ep = gPump.status(nowMs).lastWateredEpoch;
    if (ep > 0) {
      gNvs.saveLastWateredEpoch(ep);
    }
  }

  if (gPump.isLockedOut() != gLastLockoutState) {
    gLastLockoutState = gPump.isLockedOut();
    publishTelemetryNow(nowMs);
  }

  // 2. Periodic soil ADC + DHT22 sampling (default every 30s)
  const uint32_t samplePeriodMs = static_cast<uint32_t>(gCfg.sampleIntervalSec) * 1000UL;
  if ((nowMs - gLastSampleMs) >= samplePeriodMs) {
    performSensorSample(nowMs, true);
  }

  // 3. Networking, Web UI, and MQTT loop
  gWifi.loop(nowMs);
  gWeb.loop();
  gTelemetry.loop(nowMs, gWifi.isConnected());

  // 4. Periodic MQTT / HTTP / InfluxDB telemetry push
  const uint32_t reportPeriodMs = static_cast<uint32_t>(gCfg.reportIntervalSec) * 1000UL;
  if (gWifi.isConnected() && (nowMs - gLastReportMs) >= reportPeriodMs) {
    publishTelemetryNow(nowMs);
  }

  // 5. OLED refresh
  const uint32_t oledInterval = gPump.isPumpOn() ? kOledRefreshActiveMs : kOledRefreshIdleMs;
  if ((nowMs - gLastOledMs) >= oledInterval) {
    gLastOledMs = nowMs;
    gOled.renderStatus(buildSnapshot(nowMs), gCfg);
  }

  // 6. Button & status LED
  handleUserButton(nowMs);
  updateStatusLed(nowMs);

  if (gRebootPending && static_cast<int32_t>(nowMs - gRebootAtMs) >= 0) {
    setPumpOutput(false);
    ESP.restart();
  }

  delay(10);
}
