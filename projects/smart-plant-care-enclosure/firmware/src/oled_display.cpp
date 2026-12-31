#include "oled_display.h"

#include <Wire.h>
#include <cstdio>

#include "pins.h"

namespace sprout {

bool OledDisplay::begin() {
  Wire.begin(pins::kOledSda, pins::kOledScl, pins::kI2cClockHz);
  available_ = display_.begin(SSD1306_SWITCHCAPVCC, pins::kOledI2cAddr);
  if (available_) {
    display_.clearDisplay();
    display_.setTextColor(SSD1306_WHITE);
    display_.display();
  }
  return available_;
}

void OledDisplay::renderSplash(const char* version) {
  if (!available_) {
    return;
  }
  display_.clearDisplay();
  display_.setTextSize(2);
  display_.setCursor(8, 12);
  display_.print("SPROUT 80");
  display_.setTextSize(1);
  display_.setCursor(16, 36);
  display_.print("ESP32-C3 Plant Care");
  display_.setCursor(38, 50);
  display_.print("v");
  display_.print(version ? version : "2.0.0");
  display_.display();
}

void OledDisplay::renderStatus(const TelemetrySnapshot& snap, const DeviceConfig& cfg) {
  if (!available_) {
    return;
  }

  display_.clearDisplay();
  display_.setTextSize(1);

  // Header bar (y=0..10): Name + Network indicator
  display_.setCursor(0, 0);
  if (snap.wifiConnected) {
    display_.print("WIFI ");
    display_.print(snap.ipAddr);
  } else if (snap.apMode) {
    display_.print("AP 192.168.4.1");
  } else {
    display_.print("OFFLINE");
  }
  if (snap.mqttConnected) {
    display_.setCursor(116, 0);
    display_.print("MQ");
  }
  display_.drawLine(0, 10, 127, 10, SSD1306_WHITE);

  // Row 1 (y=13..29): Soil moisture % (large) + Temp / Humidity right column
  display_.setTextSize(2);
  display_.setCursor(0, 14);
  if (snap.soil.sensorFault) {
    display_.print("ERR!");
  } else {
    char soilStr[12];
    std::snprintf(soilStr, sizeof(soilStr), "%3.0f%%", static_cast<double>(snap.soil.moisturePct));
    display_.print(soilStr);
  }

  display_.setTextSize(1);
  display_.setCursor(62, 13);
  if (snap.dhtValid) {
    char tStr[16];
    std::snprintf(tStr, sizeof(tStr), "T:%4.1fC", static_cast<double>(snap.tempC));
    display_.print(tStr);
  } else {
    display_.print("T:--.-C");
  }
  display_.setCursor(62, 23);
  if (snap.dhtValid) {
    char hStr[16];
    std::snprintf(hStr, sizeof(hStr), "H:%4.1f%%", static_cast<double>(snap.humidityPct));
    display_.print(hStr);
  } else {
    display_.print("H:--.-%");
  }

  // Row 2 (y=34..41): Moisture progress bar with threshold tick
  constexpr int kBarX = 0;
  constexpr int kBarY = 34;
  constexpr int kBarW = 128;
  constexpr int kBarH = 7;
  display_.drawRect(kBarX, kBarY, kBarW, kBarH, SSD1306_WHITE);
  const int fillW = static_cast<int>((snap.soil.moisturePct * (kBarW - 4)) / 100.0f);
  if (fillW > 0 && !snap.soil.sensorFault) {
    display_.fillRect(kBarX + 2, kBarY + 2, fillW, kBarH - 4, SSD1306_WHITE);
  }
  const int thrX = kBarX + 2 + (static_cast<int>(cfg.moistureThresholdPct) * (kBarW - 4)) / 100;
  display_.drawLine(thrX, kBarY - 1, thrX, kBarY + kBarH, SSD1306_WHITE);

  // Row 3 (y=45..53): Last watered time
  char agoBuf[24];
  formatLastWateredShort(snap.pump.hasEverWatered, snap.pump.lastWateredAgoSec, agoBuf,
                         sizeof(agoBuf));
  display_.setCursor(0, 45);
  display_.print("Last: ");
  display_.print(agoBuf);

  // Row 4 (y=55..63): Pump state & safety alert
  display_.setCursor(0, 55);
  if (snap.pump.state == PumpState::kLockoutDryRun) {
    display_.fillRect(0, 54, 128, 10, SSD1306_WHITE);
    display_.setTextColor(SSD1306_BLACK);
    display_.setCursor(2, 55);
    display_.print("LOCKOUT: ");
    display_.print(PumpController::lockoutReasonToString(snap.pump.lockoutReason));
    display_.setTextColor(SSD1306_WHITE);
  } else if (snap.pump.pumpOn) {
    char pStr[24];
    std::snprintf(pStr, sizeof(pStr), "PUMP: ON (%lus left)",
                  static_cast<unsigned long>(snap.pump.remainingRunSec));
    display_.print(pStr);
  } else if (snap.pump.state == PumpState::kCooldown) {
    char pStr[24];
    std::snprintf(pStr, sizeof(pStr), "PUMP: COOL (%lus)",
                  static_cast<unsigned long>(snap.pump.cooldownRemainingSec));
    display_.print(pStr);
  } else {
    char pStr[28];
    std::snprintf(pStr, sizeof(pStr), "PUMP: IDLE (Thr %u%%)",
                  static_cast<unsigned>(cfg.moistureThresholdPct));
    display_.print(pStr);
  }

  display_.display();
}

}  // namespace sprout
