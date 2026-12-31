#pragma once

#include <cstddef>
#include <cstdint>

namespace sprout {

template <typename T>
constexpr T clampVal(T v, T lo, T hi) {
  return (v < lo) ? lo : ((v > hi) ? hi : v);
}

static constexpr uint32_t kConfigSchemaVersion = 1;
static constexpr uint8_t kHardMaxContinuousRunSec = 60;
static constexpr uint16_t kDefaultAdcDryMv = 2450;
static constexpr uint16_t kDefaultAdcWetMv = 1100;

enum class HttpReportMode : uint8_t {
  kJsonWebhook = 0,
  kInfluxDbV2 = 1,
};

struct DeviceConfig {
  uint32_t schemaVersion = kConfigSchemaVersion;

  // WiFi & mDNS
  char wifiSsid[33] = "";
  char wifiPass[65] = "";
  char mdnsHost[33] = "plant";
  char deviceName[33] = "Sprout80";

  // Watering & Sensor Calibration
  bool autoWaterEnabled = true;
  uint16_t sampleIntervalSec = 30;
  uint8_t moistureThresholdPct = 35;
  uint8_t pumpDurationSec = 8;
  uint8_t maxContinuousRunSec = kHardMaxContinuousRunSec;
  uint16_t cooldownSec = 300;
  uint8_t dryRunMaxCycles = 3;
  uint16_t adcDryMv = kDefaultAdcDryMv;
  uint16_t adcWetMv = kDefaultAdcWetMv;
  bool useWaterLevelSwitch = false;

  // MQTT & Home Assistant
  bool mqttEnabled = false;
  char mqttHost[65] = "";
  uint16_t mqttPort = 1883;
  char mqttUser[33] = "";
  char mqttPass[65] = "";
  char mqttBaseTopic[65] = "sprout80";
  bool haDiscoveryEnabled = true;

  // HTTP Webhook / InfluxDB v2
  bool httpEnabled = false;
  HttpReportMode httpMode = HttpReportMode::kJsonWebhook;
  char httpUrl[161] = "";
  char httpToken[97] = "";
  char influxOrg[49] = "";
  char influxBucket[49] = "plant_care";
  uint16_t reportIntervalSec = 60;
};

DeviceConfig makeDefaultConfig();
void copyStrSafe(char* dst, size_t dstSize, const char* src);
void sanitizeMdnsHost(char* host, size_t hostSize);
void sanitizeConfig(DeviceConfig& cfg);

}  // namespace sprout
