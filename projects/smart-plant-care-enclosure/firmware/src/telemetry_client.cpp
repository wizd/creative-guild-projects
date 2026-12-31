#include "telemetry_client.h"

#include <ArduinoJson.h>
#include <HTTPClient.h>
#include <cstdio>
#include <cstring>

namespace sprout {

namespace {
constexpr uint32_t kMqttRetryMs = 10000UL;
}  // namespace

TelemetryClient::TelemetryClient() : mqtt_(wifiClient_) {
  mqtt_.setBufferSize(1024);
}

void TelemetryClient::begin(const DeviceConfig& cfg, const char* deviceId,
                            RemoteCommandCallback cb) {
  copyStrSafe(deviceId_, sizeof(deviceId_), deviceId);
  onCmd_ = cb;
  mqtt_.setCallback([this](char* topic, uint8_t* payload, unsigned int length) {
    this->handleMqttMessage(topic, payload, length);
  });
  applyConfig(cfg);
}

void TelemetryClient::applyConfig(const DeviceConfig& cfg) {
  cfg_ = cfg;
  sanitizeConfig(cfg_);
  discoveryPublished_ = false;
  if (mqtt_.connected()) {
    mqtt_.disconnect();
  }
  if (cfg_.mqttEnabled && cfg_.mqttHost[0] != '\0') {
    mqtt_.setServer(cfg_.mqttHost, cfg_.mqttPort);
  }
}

bool TelemetryClient::isMqttConnected() {
  return cfg_.mqttEnabled && mqtt_.connected();
}

void TelemetryClient::loop(uint32_t nowMs, bool wifiConnected) {
  if (!cfg_.mqttEnabled || !wifiConnected || cfg_.mqttHost[0] == '\0') {
    return;
  }
  if (!mqtt_.connected()) {
    if (lastMqttReconnectMs_ == 0 || (nowMs - lastMqttReconnectMs_) >= kMqttRetryMs) {
      lastMqttReconnectMs_ = nowMs;
      connectMqtt();
    }
    return;
  }
  mqtt_.loop();
}

void TelemetryClient::connectMqtt() {
  char willTopic[96];
  char cmdTopic[96];
  std::snprintf(willTopic, sizeof(willTopic), "%s/status", cfg_.mqttBaseTopic);
  std::snprintf(cmdTopic, sizeof(cmdTopic), "%s/cmd", cfg_.mqttBaseTopic);

  bool ok = false;
  if (cfg_.mqttUser[0] != '\0') {
    ok = mqtt_.connect(deviceId_, cfg_.mqttUser, cfg_.mqttPass, willTopic, 1, true, "offline");
  } else {
    ok = mqtt_.connect(deviceId_, willTopic, 1, true, "offline");
  }

  if (ok) {
    mqtt_.publish(willTopic, "online", true);
    mqtt_.subscribe(cmdTopic);
    if (cfg_.haDiscoveryEnabled && !discoveryPublished_) {
      publishHaDiscovery();
      discoveryPublished_ = true;
    }
  }
}

void TelemetryClient::publishHaDiscovery() {
  char topic[128];
  char payload[640];

  struct SensorDef {
    const char* key;
    const char* name;
    const char* unit;
    const char* devClass;
    const char* tpl;
  };
  const SensorDef sensors[] = {
      {"soil_moisture", "Soil Moisture", "%", "moisture", "{{ value_json.soil_moisture }}"},
      {"temperature", "Temperature", "°C", "temperature", "{{ value_json.temperature }}"},
      {"humidity", "Air Humidity", "%", "humidity", "{{ value_json.humidity }}"},
  };

  for (const auto& s : sensors) {
    std::snprintf(topic, sizeof(topic), "homeassistant/sensor/%s_%s/config", deviceId_, s.key);
    formatHaSensorDiscovery(deviceId_, cfg_.deviceName, cfg_.mqttBaseTopic, s.key, s.name, s.unit,
                            s.devClass, s.tpl, payload, sizeof(payload));
    mqtt_.publish(topic, payload, true);
  }

  std::snprintf(topic, sizeof(topic), "homeassistant/binary_sensor/%s_pump/config", deviceId_);
  formatHaBinaryDiscovery(deviceId_, cfg_.deviceName, cfg_.mqttBaseTopic, "pump", "Water Pump",
                          "running", "{{ 'true' if value_json.pump_on else 'false' }}", payload,
                          sizeof(payload));
  mqtt_.publish(topic, payload, true);

  std::snprintf(topic, sizeof(topic), "homeassistant/binary_sensor/%s_lockout/config", deviceId_);
  formatHaBinaryDiscovery(deviceId_, cfg_.deviceName, cfg_.mqttBaseTopic, "lockout",
                          "Dry-Run Lockout", "problem",
                          "{{ 'true' if value_json.lockout else 'false' }}", payload,
                          sizeof(payload));
  mqtt_.publish(topic, payload, true);
}

void TelemetryClient::handleMqttMessage(char* /*topic*/, uint8_t* payload, unsigned int length) {
  if (!onCmd_ || !payload || length == 0) {
    return;
  }
  char msg[192];
  const size_t n = std::min<size_t>(length, sizeof(msg) - 1);
  std::memcpy(msg, payload, n);
  msg[n] = '\0';

  if (std::strcmp(msg, "WATER") == 0) {
    onCmd_(RemoteAction::kWater, cfg_.pumpDurationSec);
    return;
  }
  if (std::strcmp(msg, "STOP") == 0) {
    onCmd_(RemoteAction::kStop, 0);
    return;
  }
  if (std::strcmp(msg, "RESET_LOCKOUT") == 0) {
    onCmd_(RemoteAction::kResetLockout, 0);
    return;
  }

  JsonDocument doc;
  if (deserializeJson(doc, msg) == DeserializationError::Ok) {
    const char* action = doc["action"] | "";
    if (std::strcmp(action, "water") == 0) {
      const uint32_t dur = doc["duration"] | cfg_.pumpDurationSec;
      onCmd_(RemoteAction::kWater, dur);
    } else if (std::strcmp(action, "stop") == 0) {
      onCmd_(RemoteAction::kStop, 0);
    } else if (std::strcmp(action, "reset_lockout") == 0) {
      onCmd_(RemoteAction::kResetLockout, 0);
    }
  }
}

bool TelemetryClient::publishMqttState(const TelemetrySnapshot& snap) {
  if (!isMqttConnected()) {
    return false;
  }
  char topic[96];
  char payload[768];
  std::snprintf(topic, sizeof(topic), "%s/state", cfg_.mqttBaseTopic);
  formatStateJson(snap, payload, sizeof(payload));
  return mqtt_.publish(topic, payload, true);
}

bool TelemetryClient::pushHttpTelemetry(const TelemetrySnapshot& snap) {
  if (!cfg_.httpEnabled || cfg_.httpUrl[0] == '\0') {
    return false;
  }

  HTTPClient http;
  http.setTimeout(5000);
  String targetUrl(cfg_.httpUrl);
  char payload[768];

  if (cfg_.httpMode == HttpReportMode::kInfluxDbV2) {
    if (targetUrl.indexOf('?') < 0 && cfg_.influxOrg[0] != '\0') {
      targetUrl += "?org=";
      targetUrl += cfg_.influxOrg;
      targetUrl += "&bucket=";
      targetUrl += cfg_.influxBucket;
      targetUrl += "&precision=s";
    }
    if (!http.begin(targetUrl)) {
      return false;
    }
    http.addHeader("Content-Type", "text/plain; charset=utf-8");
    if (cfg_.httpToken[0] != '\0') {
      String auth = "Token ";
      auth += cfg_.httpToken;
      http.addHeader("Authorization", auth);
    }
    formatInfluxLine(snap, cfg_.influxBucket, payload, sizeof(payload));
  } else {
    if (!http.begin(targetUrl)) {
      return false;
    }
    http.addHeader("Content-Type", "application/json");
    if (cfg_.httpToken[0] != '\0') {
      String auth = "Bearer ";
      auth += cfg_.httpToken;
      http.addHeader("Authorization", auth);
    }
    formatStateJson(snap, payload, sizeof(payload));
  }

  const int code = http.POST(reinterpret_cast<uint8_t*>(payload), std::strlen(payload));
  http.end();
  return code >= 200 && code < 300;
}

}  // namespace sprout
