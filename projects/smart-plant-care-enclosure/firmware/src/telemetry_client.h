#pragma once

#include <PubSubClient.h>
#include <WiFiClient.h>
#include <cstdint>
#include <functional>

#include "config_model.h"
#include "telemetry_format.h"

namespace sprout {

enum class RemoteAction : uint8_t {
  kNone = 0,
  kWater = 1,
  kStop = 2,
  kResetLockout = 3,
};

using RemoteCommandCallback = std::function<void(RemoteAction action, uint32_t durationSec)>;

class TelemetryClient {
 public:
  TelemetryClient();

  void begin(const DeviceConfig& cfg, const char* deviceId, RemoteCommandCallback cb);
  void applyConfig(const DeviceConfig& cfg);
  void loop(uint32_t nowMs, bool wifiConnected);

  bool publishMqttState(const TelemetrySnapshot& snap);
  bool pushHttpTelemetry(const TelemetrySnapshot& snap);
  bool isMqttConnected();

 private:
  void connectMqtt();
  void publishHaDiscovery();
  void handleMqttMessage(char* topic, uint8_t* payload, unsigned int length);

  WiFiClient wifiClient_;
  PubSubClient mqtt_;
  DeviceConfig cfg_{};
  char deviceId_[24] = "sprout80";
  RemoteCommandCallback onCmd_;

  uint32_t lastMqttReconnectMs_ = 0;
  bool discoveryPublished_ = false;
};

}  // namespace sprout
