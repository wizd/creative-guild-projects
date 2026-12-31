#pragma once

#include <Arduino.h>

#include "aqi_calculator.h"
#include "config.h"

namespace airlight {

struct AppConfig {
  String hostname = AIRLIGHT_DEFAULT_HOSTNAME;
  String wifi_ssid = "";
  String wifi_password = "";
  AqiStandard standard = AqiStandard::CN_HJ633;
  bool led_enabled = true;
  uint8_t brightness = LED_DEFAULT_BRIGHTNESS;

  bool mqtt_enabled = false;
  String mqtt_host = "";
  uint16_t mqtt_port = MQTT_DEFAULT_PORT;
  String mqtt_user = "";
  String mqtt_password = "";
  String mqtt_topic = MQTT_DEFAULT_TOPIC_PREFIX;
  uint16_t mqtt_interval = MQTT_DEFAULT_INTERVAL_SEC;
  bool ha_discovery = true;
};

void loadConfig(AppConfig& cfg);
void saveConfig(const AppConfig& cfg);
void clearWifiConfig(AppConfig& cfg);

}  // namespace airlight
