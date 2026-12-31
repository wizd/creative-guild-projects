#include "mqtt_client.h"

#include <ArduinoJson.h>
#include <WiFi.h>

#include "config.h"

namespace airlight {

MqttTelemetryClient::MqttTelemetryClient() : mqtt_(wifi_client_) {
  mqtt_.setBufferSize(1024);
}

void MqttTelemetryClient::begin(const AppConfig& cfg) {
  uint8_t mac[6] = {};
  WiFi.macAddress(mac);
  char cid[32];
  snprintf(cid, sizeof(cid), "myco-airlight-%02X%02X%02X", mac[3], mac[4], mac[5]);
  client_id_ = cid;
  reconfigure(cfg);
}

void MqttTelemetryClient::reconfigure(const AppConfig& cfg) {
  if (mqtt_.connected()) {
    mqtt_.disconnect();
  }
  enabled_ = cfg.mqtt_enabled && !cfg.mqtt_host.isEmpty();
  host_ = cfg.mqtt_host;
  port_ = cfg.mqtt_port == 0 ? MQTT_DEFAULT_PORT : cfg.mqtt_port;
  user_ = cfg.mqtt_user;
  password_ = cfg.mqtt_password;
  topic_prefix_ = cfg.mqtt_topic.isEmpty() ? String(MQTT_DEFAULT_TOPIC_PREFIX) : cfg.mqtt_topic;
  interval_sec_ = cfg.mqtt_interval < 5 ? 5 : cfg.mqtt_interval;
  ha_discovery_ = cfg.ha_discovery;
  discovery_sent_ = false;
  backoff_ms_ = 5000UL;
  last_reconnect_ms_ = 0;

  if (enabled_) {
    mqtt_.setServer(host_.c_str(), port_);
  }
}

bool MqttTelemetryClient::tryConnect() {
  const String lwt_topic = topic_prefix_ + "/availability";
  bool ok = false;
  if (user_.isEmpty()) {
    ok = mqtt_.connect(client_id_.c_str(), lwt_topic.c_str(), 1, true, "offline");
  } else {
    ok = mqtt_.connect(
        client_id_.c_str(),
        user_.c_str(),
        password_.c_str(),
        lwt_topic.c_str(),
        1,
        true,
        "offline");
  }

  if (ok) {
    Serial.printf("[MQTT] Connected to %s:%u\n", host_.c_str(), port_);
    mqtt_.publish(lwt_topic.c_str(), "online", true);
    backoff_ms_ = 5000UL;
    if (ha_discovery_ && !discovery_sent_) {
      publishHaDiscovery();
      discovery_sent_ = true;
    }
  } else {
    Serial.printf("[MQTT] Connect failed (rc=%d), retry in %lu ms\n",
                  mqtt_.state(), static_cast<unsigned long>(backoff_ms_));
    backoff_ms_ = backoff_ms_ < 60000UL ? backoff_ms_ * 2UL : 60000UL;
  }
  return ok;
}

void MqttTelemetryClient::publishHaSensor(
    const char* object_id,
    const char* name,
    const char* value_tpl,
    const char* unit,
    const char* device_class) {
  JsonDocument doc;
  doc["name"] = name;
  doc["uniq_id"] = client_id_ + "_" + object_id;
  doc["stat_t"] = topic_prefix_ + "/state";
  doc["avty_t"] = topic_prefix_ + "/availability";
  doc["val_tpl"] = value_tpl;
  if (unit && unit[0] != '\0') {
    doc["unit_of_meas"] = unit;
  }
  if (device_class && device_class[0] != '\0') {
    doc["dev_cla"] = device_class;
  }
  doc["stat_cla"] = "measurement";

  JsonObject dev = doc["dev"].to<JsonObject>();
  JsonArray ids = dev["ids"].to<JsonArray>();
  ids.add(client_id_);
  dev["name"] = "Myco AirLight";
  dev["mdl"] = AIRLIGHT_MODEL;
  dev["mf"] = "Maker Guild #21";
  dev["sw"] = AIRLIGHT_VERSION;

  String topic = String("homeassistant/sensor/") + client_id_ + "_" + object_id + "/config";
  String payload;
  serializeJson(doc, payload);
  mqtt_.publish(topic.c_str(), payload.c_str(), true);
}

void MqttTelemetryClient::publishHaDiscovery() {
  publishHaSensor("aqi", "AQI", "{{ value_json.aqi }}", "AQI", "aqi");
  publishHaSensor("pm25", "PM2.5", "{{ value_json.pm2_5 }}", "µg/m³", "pm25");
  publishHaSensor("pm10", "PM10", "{{ value_json.pm10 }}", "µg/m³", "pm10");
  publishHaSensor("pm1", "PM1.0", "{{ value_json.pm1_0 }}", "µg/m³", "pm1");
}

void MqttTelemetryClient::loop(bool wifi_connected) {
  if (!enabled_ || !wifi_connected) {
    return;
  }
  if (mqtt_.connected()) {
    mqtt_.loop();
    return;
  }
  const uint32_t now = millis();
  if (last_reconnect_ms_ == 0 || (now - last_reconnect_ms_) >= backoff_ms_) {
    last_reconnect_ms_ = now;
    tryConnect();
  }
}

void MqttTelemetryClient::publishTelemetry(
    const PmsReading& reading,
    const AqiResult& active_aqi,
    const AqiResult& cn_aqi,
    const AqiResult& us_aqi,
    int32_t rssi,
    uint32_t uptime_s,
    bool force) {
  if (!enabled_ || !mqtt_.connected()) {
    return;
  }
  const uint32_t now = millis();
  const uint32_t interval_ms = static_cast<uint32_t>(interval_sec_) * 1000UL;
  if (!force && last_publish_ms_ != 0 && (now - last_publish_ms_) < interval_ms) {
    return;
  }
  last_publish_ms_ = now;

  JsonDocument doc;
  doc["pm1_0"] = reading.pm1_0_atm;
  doc["pm2_5"] = reading.pm2_5_atm;
  doc["pm10"] = reading.pm10_atm;
  doc["aqi"] = active_aqi.aqi;
  doc["aqi_cn"] = cn_aqi.aqi;
  doc["aqi_us"] = us_aqi.aqi;
  doc["standard"] = standardCode(active_aqi.standard);
  doc["band"] = bandCode(active_aqi.band);
  doc["primary"] = pollutantName(active_aqi.primary);
  doc["rssi"] = rssi;
  doc["uptime_s"] = uptime_s;

  String payload;
  serializeJson(doc, payload);
  const String topic = topic_prefix_ + "/state";
  mqtt_.publish(topic.c_str(), payload.c_str(), false);
}

}  // namespace airlight
