#pragma once

#include <cstddef>
#include <cstdint>

#include "pump_controller.h"
#include "soil_sensor.h"

namespace sprout {

struct TelemetrySnapshot {
  const char* deviceId = "sprout80";
  const char* deviceName = "Sprout80";
  const char* ipAddr = "0.0.0.0";
  SoilReading soil{};
  float tempC = 0.0f;
  float humidityPct = 0.0f;
  bool dhtValid = false;
  PumpStatus pump{};
  uint32_t uptimeSec = 0;
  int32_t wifiRssi = 0;
  uint32_t freeHeap = 0;
  bool wifiConnected = false;
  bool apMode = false;
  bool mqttConnected = false;
};

size_t formatLastWateredShort(bool hasWatered, uint32_t agoSec, char* out, size_t outSize);
size_t formatStateJson(const TelemetrySnapshot& snap, char* out, size_t outSize);
size_t formatInfluxLine(const TelemetrySnapshot& snap, const char* measurement, char* out,
                        size_t outSize);
size_t formatHaSensorDiscovery(const char* deviceId, const char* deviceName, const char* baseTopic,
                               const char* key, const char* name, const char* unit,
                               const char* deviceClass, const char* valueTemplate, char* out,
                               size_t outSize);
size_t formatHaBinaryDiscovery(const char* deviceId, const char* deviceName, const char* baseTopic,
                               const char* key, const char* name, const char* deviceClass,
                               const char* valueTemplate, char* out, size_t outSize);

}  // namespace sprout
