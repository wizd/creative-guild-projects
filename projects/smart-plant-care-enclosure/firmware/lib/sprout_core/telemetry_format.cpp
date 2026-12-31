#include "telemetry_format.h"

#include <cstdio>
#include <cstring>

namespace sprout {

namespace {

void escapeTagValue(const char* src, char* dst, size_t dstSize) {
  if (!dst || dstSize == 0) {
    return;
  }
  size_t w = 0;
  if (src) {
    for (size_t i = 0; src[i] != '\0' && w + 2 < dstSize; ++i) {
      char c = src[i];
      if (c == ',' || c == '=' || c == ' ') {
        dst[w++] = '\\';
      }
      dst[w++] = c;
    }
  }
  dst[w] = '\0';
}

}  // namespace

size_t formatLastWateredShort(bool hasWatered, uint32_t agoSec, char* out, size_t outSize) {
  if (!out || outSize == 0) {
    return 0;
  }
  if (!hasWatered) {
    return static_cast<size_t>(std::snprintf(out, outSize, "Never"));
  }
  if (agoSec < 60) {
    return static_cast<size_t>(std::snprintf(out, outSize, "%lus ago",
                                             static_cast<unsigned long>(agoSec)));
  }
  if (agoSec < 3600) {
    return static_cast<size_t>(std::snprintf(out, outSize, "%lum ago",
                                             static_cast<unsigned long>(agoSec / 60)));
  }
  if (agoSec < 86400) {
    return static_cast<size_t>(std::snprintf(out, outSize, "%luh ago",
                                             static_cast<unsigned long>(agoSec / 3600)));
  }
  return static_cast<size_t>(std::snprintf(out, outSize, "%lud ago",
                                           static_cast<unsigned long>(agoSec / 86400)));
}

size_t formatStateJson(const TelemetrySnapshot& snap, char* out, size_t outSize) {
  if (!out || outSize == 0) {
    return 0;
  }
  char tempBuf[24];
  char humBuf[24];
  if (snap.dhtValid) {
    std::snprintf(tempBuf, sizeof(tempBuf), "%.1f", static_cast<double>(snap.tempC));
    std::snprintf(humBuf, sizeof(humBuf), "%.1f", static_cast<double>(snap.humidityPct));
  } else {
    std::snprintf(tempBuf, sizeof(tempBuf), "null");
    std::snprintf(humBuf, sizeof(humBuf), "null");
  }

  char agoBuf[24];
  formatLastWateredShort(snap.pump.hasEverWatered, snap.pump.lastWateredAgoSec, agoBuf,
                         sizeof(agoBuf));

  const int n = std::snprintf(
      out, outSize,
      "{\"device_id\":\"%s\",\"device_name\":\"%s\",\"ip\":\"%s\","
      "\"soil_moisture\":%.1f,\"soil_mv\":%u,\"soil_fault\":%s,\"soil_fault_reason\":\"%s\","
      "\"temperature\":%s,\"humidity\":%s,\"dht_valid\":%s,"
      "\"pump_on\":%s,\"pump_state\":\"%s\",\"lockout\":%s,\"lockout_reason\":\"%s\","
      "\"remaining_run_sec\":%lu,\"cooldown_sec\":%lu,\"continuous_run_ms\":%lu,"
      "\"watering_count\":%lu,\"last_watered_epoch\":%llu,\"last_watered_ago_sec\":%lu,"
      "\"last_watered_text\":\"%s\",\"uptime_sec\":%lu,\"wifi_rssi\":%ld,"
      "\"wifi_connected\":%s,\"ap_mode\":%s,\"mqtt_connected\":%s,\"free_heap\":%lu}",
      snap.deviceId ? snap.deviceId : "sprout80",
      snap.deviceName ? snap.deviceName : "Sprout80",
      snap.ipAddr ? snap.ipAddr : "0.0.0.0",
      static_cast<double>(snap.soil.moisturePct),
      static_cast<unsigned>(snap.soil.rawMv),
      snap.soil.sensorFault ? "true" : "false",
      snap.soil.faultReason ? snap.soil.faultReason : "OK",
      tempBuf,
      humBuf,
      snap.dhtValid ? "true" : "false",
      snap.pump.pumpOn ? "true" : "false",
      PumpController::stateToString(snap.pump.state),
      (snap.pump.state == PumpState::kLockoutDryRun) ? "true" : "false",
      PumpController::lockoutReasonToString(snap.pump.lockoutReason),
      static_cast<unsigned long>(snap.pump.remainingRunSec),
      static_cast<unsigned long>(snap.pump.cooldownRemainingSec),
      static_cast<unsigned long>(snap.pump.continuousRunMs),
      static_cast<unsigned long>(snap.pump.totalWateringCount),
      static_cast<unsigned long long>(snap.pump.lastWateredEpoch),
      static_cast<unsigned long>(snap.pump.lastWateredAgoSec),
      agoBuf,
      static_cast<unsigned long>(snap.uptimeSec),
      static_cast<long>(snap.wifiRssi),
      snap.wifiConnected ? "true" : "false",
      snap.apMode ? "true" : "false",
      snap.mqttConnected ? "true" : "false",
      static_cast<unsigned long>(snap.freeHeap));
  return n > 0 ? static_cast<size_t>(n) : 0;
}

size_t formatInfluxLine(const TelemetrySnapshot& snap, const char* measurement, char* out,
                        size_t outSize) {
  if (!out || outSize == 0) {
    return 0;
  }
  char escMeas[64];
  char escDev[64];
  escapeTagValue((measurement && measurement[0]) ? measurement : "plant_care", escMeas,
                 sizeof(escMeas));
  escapeTagValue((snap.deviceId && snap.deviceId[0]) ? snap.deviceId : "sprout80", escDev,
                 sizeof(escDev));

  int n = 0;
  if (snap.dhtValid) {
    n = std::snprintf(
        out, outSize,
        "%s,device=%s soil_moisture=%.1f,soil_mv=%ui,soil_fault=%di,"
        "temperature=%.1f,humidity=%.1f,pump_on=%di,lockout=%di,wifi_rssi=%ldi,uptime_sec=%lui",
        escMeas, escDev, static_cast<double>(snap.soil.moisturePct),
        static_cast<unsigned>(snap.soil.rawMv), snap.soil.sensorFault ? 1 : 0,
        static_cast<double>(snap.tempC), static_cast<double>(snap.humidityPct),
        snap.pump.pumpOn ? 1 : 0, (snap.pump.state == PumpState::kLockoutDryRun) ? 1 : 0,
        static_cast<long>(snap.wifiRssi), static_cast<unsigned long>(snap.uptimeSec));
  } else {
    n = std::snprintf(
        out, outSize,
        "%s,device=%s soil_moisture=%.1f,soil_mv=%ui,soil_fault=%di,"
        "pump_on=%di,lockout=%di,wifi_rssi=%ldi,uptime_sec=%lui",
        escMeas, escDev, static_cast<double>(snap.soil.moisturePct),
        static_cast<unsigned>(snap.soil.rawMv), snap.soil.sensorFault ? 1 : 0,
        snap.pump.pumpOn ? 1 : 0, (snap.pump.state == PumpState::kLockoutDryRun) ? 1 : 0,
        static_cast<long>(snap.wifiRssi), static_cast<unsigned long>(snap.uptimeSec));
  }
  return n > 0 ? static_cast<size_t>(n) : 0;
}

size_t formatHaSensorDiscovery(const char* deviceId, const char* deviceName, const char* baseTopic,
                               const char* key, const char* name, const char* unit,
                               const char* deviceClass, const char* valueTemplate, char* out,
                               size_t outSize) {
  if (!out || outSize == 0) {
    return 0;
  }
  const int n = std::snprintf(
      out, outSize,
      "{\"name\":\"%s\",\"uniq_id\":\"%s_%s\",\"stat_t\":\"%s/state\","
      "\"avty_t\":\"%s/status\",\"unit_of_meas\":\"%s\",\"dev_cla\":\"%s\","
      "\"stat_cla\":\"measurement\",\"val_tpl\":\"%s\","
      "\"dev\":{\"ids\":[\"%s\"],\"name\":\"%s\",\"mf\":\"MakerGuild\","
      "\"mdl\":\"Sprout 80 ESP32-C3\"}}",
      name, deviceId, key, baseTopic, baseTopic, unit, deviceClass, valueTemplate, deviceId,
      deviceName);
  return n > 0 ? static_cast<size_t>(n) : 0;
}

size_t formatHaBinaryDiscovery(const char* deviceId, const char* deviceName, const char* baseTopic,
                               const char* key, const char* name, const char* deviceClass,
                               const char* valueTemplate, char* out, size_t outSize) {
  if (!out || outSize == 0) {
    return 0;
  }
  const int n = std::snprintf(
      out, outSize,
      "{\"name\":\"%s\",\"uniq_id\":\"%s_%s\",\"stat_t\":\"%s/state\","
      "\"avty_t\":\"%s/status\",\"dev_cla\":\"%s\",\"pl_on\":\"true\",\"pl_off\":\"false\","
      "\"val_tpl\":\"%s\","
      "\"dev\":{\"ids\":[\"%s\"],\"name\":\"%s\",\"mf\":\"MakerGuild\","
      "\"mdl\":\"Sprout 80 ESP32-C3\"}}",
      name, deviceId, key, baseTopic, baseTopic, deviceClass, valueTemplate, deviceId, deviceName);
  return n > 0 ? static_cast<size_t>(n) : 0;
}

}  // namespace sprout
