#pragma once

#include <Arduino.h>
#include <PubSubClient.h>
#include <WiFiClient.h>

#include "aqi_calculator.h"
#include "config_store.h"
#include "pms5003_parser.h"

namespace airlight {

class MqttTelemetryClient {
 public:
  MqttTelemetryClient();

  void begin(const AppConfig& cfg);
  void reconfigure(const AppConfig& cfg);
  void loop(bool wifi_connected);

  void publishTelemetry(
      const PmsReading& reading,
      const AqiResult& active_aqi,
      const AqiResult& cn_aqi,
      const AqiResult& us_aqi,
      int32_t rssi,
      uint32_t uptime_s,
      bool force = false);

  bool isEnabled() const { return enabled_; }
  bool isConnected() { return enabled_ && mqtt_.connected(); }

 private:
  bool tryConnect();
  void publishHaDiscovery();
  void publishHaSensor(
      const char* object_id,
      const char* name,
      const char* value_tpl,
      const char* unit,
      const char* device_class);

  WiFiClient wifi_client_;
  PubSubClient mqtt_;

  bool enabled_ = false;
  bool ha_discovery_ = true;
  bool discovery_sent_ = false;
  String host_;
  uint16_t port_ = MQTT_DEFAULT_PORT;
  String user_;
  String password_;
  String topic_prefix_ = MQTT_DEFAULT_TOPIC_PREFIX;
  uint16_t interval_sec_ = MQTT_DEFAULT_INTERVAL_SEC;
  String client_id_;

  uint32_t last_reconnect_ms_ = 0;
  uint32_t backoff_ms_ = 5000UL;
  uint32_t last_publish_ms_ = 0;
};

}  // namespace airlight
