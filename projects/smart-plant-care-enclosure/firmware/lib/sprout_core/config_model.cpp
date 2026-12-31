#include "config_model.h"

#include <algorithm>
#include <cctype>
#include <cstring>

namespace sprout {

DeviceConfig makeDefaultConfig() {
  DeviceConfig cfg{};
  sanitizeConfig(cfg);
  return cfg;
}

void copyStrSafe(char* dst, size_t dstSize, const char* src) {
  if (!dst || dstSize == 0) {
    return;
  }
  if (!src) {
    dst[0] = '\0';
    return;
  }
  std::strncpy(dst, src, dstSize - 1);
  dst[dstSize - 1] = '\0';
}

void sanitizeMdnsHost(char* host, size_t hostSize) {
  if (!host || hostSize == 0) {
    return;
  }
  host[hostSize - 1] = '\0';
  size_t writeIdx = 0;
  for (size_t i = 0; host[i] != '\0' && writeIdx + 1 < hostSize; ++i) {
    unsigned char ch = static_cast<unsigned char>(host[i]);
    if (std::isalnum(ch)) {
      host[writeIdx++] = static_cast<char>(std::tolower(ch));
    } else if ((ch == '-' || ch == '_') && writeIdx > 0) {
      host[writeIdx++] = '-';
    }
  }
  while (writeIdx > 0 && host[writeIdx - 1] == '-') {
    --writeIdx;
  }
  host[writeIdx] = '\0';
  if (writeIdx == 0) {
    copyStrSafe(host, hostSize, "plant");
  }
}

void sanitizeConfig(DeviceConfig& cfg) {
  cfg.schemaVersion = kConfigSchemaVersion;

  cfg.wifiSsid[sizeof(cfg.wifiSsid) - 1] = '\0';
  cfg.wifiPass[sizeof(cfg.wifiPass) - 1] = '\0';
  cfg.mdnsHost[sizeof(cfg.mdnsHost) - 1] = '\0';
  cfg.deviceName[sizeof(cfg.deviceName) - 1] = '\0';
  cfg.mqttHost[sizeof(cfg.mqttHost) - 1] = '\0';
  cfg.mqttUser[sizeof(cfg.mqttUser) - 1] = '\0';
  cfg.mqttPass[sizeof(cfg.mqttPass) - 1] = '\0';
  cfg.mqttBaseTopic[sizeof(cfg.mqttBaseTopic) - 1] = '\0';
  cfg.httpUrl[sizeof(cfg.httpUrl) - 1] = '\0';
  cfg.httpToken[sizeof(cfg.httpToken) - 1] = '\0';
  cfg.influxOrg[sizeof(cfg.influxOrg) - 1] = '\0';
  cfg.influxBucket[sizeof(cfg.influxBucket) - 1] = '\0';

  sanitizeMdnsHost(cfg.mdnsHost, sizeof(cfg.mdnsHost));
  if (cfg.deviceName[0] == '\0') {
    copyStrSafe(cfg.deviceName, sizeof(cfg.deviceName), "Sprout80");
  }
  if (cfg.mqttBaseTopic[0] == '\0') {
    copyStrSafe(cfg.mqttBaseTopic, sizeof(cfg.mqttBaseTopic), "sprout80");
  }
  if (cfg.influxBucket[0] == '\0') {
    copyStrSafe(cfg.influxBucket, sizeof(cfg.influxBucket), "plant_care");
  }

  cfg.sampleIntervalSec = clampVal<uint16_t>(cfg.sampleIntervalSec, 5, 3600);
  cfg.moistureThresholdPct = clampVal<uint8_t>(cfg.moistureThresholdPct, 5, 90);

  // Hard continuous runtime safety limit: never above 60 seconds.
  cfg.maxContinuousRunSec =
      clampVal<uint8_t>(cfg.maxContinuousRunSec, 5, kHardMaxContinuousRunSec);
  cfg.pumpDurationSec =
      clampVal<uint8_t>(cfg.pumpDurationSec, 1, cfg.maxContinuousRunSec);

  cfg.cooldownSec = clampVal<uint16_t>(cfg.cooldownSec, 10, 65000);
  cfg.dryRunMaxCycles = clampVal<uint8_t>(cfg.dryRunMaxCycles, 1, 10);

  cfg.adcDryMv = clampVal<uint16_t>(cfg.adcDryMv, 500, 3300);
  cfg.adcWetMv = clampVal<uint16_t>(cfg.adcWetMv, 100, 3000);
  if (cfg.adcDryMv <= cfg.adcWetMv + 100) {
    cfg.adcDryMv = kDefaultAdcDryMv;
    cfg.adcWetMv = kDefaultAdcWetMv;
  }

  if (cfg.mqttPort == 0) {
    cfg.mqttPort = 1883;
  }
  if (cfg.httpMode != HttpReportMode::kJsonWebhook &&
      cfg.httpMode != HttpReportMode::kInfluxDbV2) {
    cfg.httpMode = HttpReportMode::kJsonWebhook;
  }
  cfg.reportIntervalSec = clampVal<uint16_t>(cfg.reportIntervalSec, 10, 3600);
}

}  // namespace sprout
