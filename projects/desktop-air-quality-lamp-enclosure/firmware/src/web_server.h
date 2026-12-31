#pragma once

#include <Arduino.h>
#include <WebServer.h>

#include "aqi_calculator.h"
#include "config_store.h"
#include "history_buffer.h"
#include "led_mapper.h"
#include "mqtt_client.h"
#include "pms5003_parser.h"
#include "wifi_mdns.h"

namespace airlight {

struct RuntimeState {
  PmsReading reading;
  AqiResult aqi_cn;
  AqiResult aqi_us;
  AqiResult aqi_active;
  LedFrame last_led_frame;
  bool sensor_ok = false;
  uint32_t valid_frames = 0;
  uint32_t error_frames = 0;
  int8_t led_test_band = -1;  // -1 = auto, 0..4 = forced AqiBand preview
  bool reboot_requested = false;
  uint32_t reboot_at_ms = 0;
};

class AirlightWebServer {
 public:
  AirlightWebServer(
      AppConfig& config,
      RuntimeState& state,
      HistoryBuffer& history,
      WifiMdnsManager& wifi,
      MqttTelemetryClient& mqtt);

  void begin();
  void handleClient();

 private:
  void handleRoot();
  void handleStatus();
  void handleHistory();
  void handleGetConfig();
  void handlePostConfig();
  void handleLedTest();
  void handleReboot();
  void handleNotFound();

  WebServer server_{80};
  AppConfig& config_;
  RuntimeState& state_;
  HistoryBuffer& history_;
  WifiMdnsManager& wifi_;
  MqttTelemetryClient& mqtt_;
};

}  // namespace airlight
