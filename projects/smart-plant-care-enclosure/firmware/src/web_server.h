#pragma once

#include <WebServer.h>
#include <functional>

#include "config_model.h"
#include "telemetry_format.h"

namespace sprout {

struct WebServerHooks {
  std::function<TelemetrySnapshot()> getStatus;
  std::function<const DeviceConfig&()> getConfig;
  std::function<bool(const DeviceConfig&)> saveConfig;
  std::function<bool(uint32_t durationSec)> startManualWater;
  std::function<void()> stopPump;
  std::function<bool()> resetLockout;
  std::function<TelemetrySnapshot()> sampleNow;
  std::function<DeviceConfig()> factoryReset;
  std::function<void()> scheduleReboot;
};

class SproutWebServer {
 public:
  void begin(const WebServerHooks& hooks);
  void loop();

 private:
  void handleRoot();
  void handleGetStatus();
  void handleGetConfig();
  void handlePostConfig();
  void handlePumpWater();
  void handlePumpStop();
  void handleResetLockout();
  void handleSampleNow();
  void handleFactoryReset();
  void handleReboot();

  String serializePublicConfig(const DeviceConfig& cfg);

  WebServer server_{80};
  WebServerHooks hooks_{};
};

}  // namespace sprout
