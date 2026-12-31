#include "web_server.h"

#include <ArduinoJson.h>

#include "web_ui.h"

namespace sprout {

void SproutWebServer::begin(const WebServerHooks& hooks) {
  hooks_ = hooks;

  server_.on("/", HTTP_GET, [this]() { handleRoot(); });
  server_.on("/api/status", HTTP_GET, [this]() { handleGetStatus(); });
  server_.on("/api/config", HTTP_GET, [this]() { handleGetConfig(); });
  server_.on("/api/config", HTTP_POST, [this]() { handlePostConfig(); });
  server_.on("/api/pump/water", HTTP_POST, [this]() { handlePumpWater(); });
  server_.on("/api/pump/stop", HTTP_POST, [this]() { handlePumpStop(); });
  server_.on("/api/pump/reset-lockout", HTTP_POST, [this]() { handleResetLockout(); });
  server_.on("/api/sensor/sample", HTTP_POST, [this]() { handleSampleNow(); });
  server_.on("/api/system/factory-reset", HTTP_POST, [this]() { handleFactoryReset(); });
  server_.on("/api/system/reboot", HTTP_POST, [this]() { handleReboot(); });

  server_.onNotFound([this]() {
    if (server_.uri().startsWith("/api/")) {
      server_.send(404, "application/json", "{\"error\":\"Not found\"}");
    } else {
      server_.sendHeader("Location", "/", true);
      server_.send(302, "text/plain", "");
    }
  });

  server_.begin();
}

void SproutWebServer::loop() { server_.handleClient(); }

void SproutWebServer::handleRoot() {
  server_.sendHeader("Content-Encoding", "gzip");
  server_.sendHeader("Cache-Control", "no-cache");
  server_.send_P(200, "text/html; charset=utf-8", reinterpret_cast<const char*>(kWebUiGzip),
                 kWebUiGzipLen);
}

void SproutWebServer::handleGetStatus() {
  char buf[768];
  const TelemetrySnapshot snap = hooks_.getStatus();
  formatStateJson(snap, buf, sizeof(buf));
  server_.send(200, "application/json", buf);
}

String SproutWebServer::serializePublicConfig(const DeviceConfig& c) {
  JsonDocument doc;
  doc["device_name"] = c.deviceName;
  doc["mdns_host"] = c.mdnsHost;
  doc["wifi_ssid"] = c.wifiSsid;
  doc["has_wifi_pass"] = (c.wifiPass[0] != '\0');
  doc["auto_water_enabled"] = c.autoWaterEnabled;
  doc["use_water_level_switch"] = c.useWaterLevelSwitch;
  doc["moisture_threshold_pct"] = c.moistureThresholdPct;
  doc["pump_duration_sec"] = c.pumpDurationSec;
  doc["sample_interval_sec"] = c.sampleIntervalSec;
  doc["cooldown_sec"] = c.cooldownSec;
  doc["max_continuous_run_sec"] = c.maxContinuousRunSec;
  doc["dry_run_max_cycles"] = c.dryRunMaxCycles;
  doc["adc_dry_mv"] = c.adcDryMv;
  doc["adc_wet_mv"] = c.adcWetMv;
  doc["mqtt_enabled"] = c.mqttEnabled;
  doc["ha_discovery_enabled"] = c.haDiscoveryEnabled;
  doc["mqtt_host"] = c.mqttHost;
  doc["mqtt_port"] = c.mqttPort;
  doc["mqtt_user"] = c.mqttUser;
  doc["has_mqtt_pass"] = (c.mqttPass[0] != '\0');
  doc["mqtt_base_topic"] = c.mqttBaseTopic;
  doc["http_enabled"] = c.httpEnabled;
  doc["http_mode"] = static_cast<uint8_t>(c.httpMode);
  doc["http_url"] = c.httpUrl;
  doc["has_http_token"] = (c.httpToken[0] != '\0');
  doc["influx_org"] = c.influxOrg;
  doc["influx_bucket"] = c.influxBucket;
  doc["report_interval_sec"] = c.reportIntervalSec;

  String out;
  serializeJson(doc, out);
  return out;
}

void SproutWebServer::handleGetConfig() {
  server_.send(200, "application/json", serializePublicConfig(hooks_.getConfig()));
}

void SproutWebServer::handlePostConfig() {
  JsonDocument doc;
  const DeserializationError err = deserializeJson(doc, server_.arg("plain"));
  if (err != DeserializationError::Ok) {
    server_.send(400, "application/json", "{\"error\":\"Invalid JSON\"}");
    return;
  }

  DeviceConfig next = hooks_.getConfig();
  if (doc["device_name"].is<const char*>()) {
    copyStrSafe(next.deviceName, sizeof(next.deviceName), doc["device_name"].as<const char*>());
  }
  if (doc["mdns_host"].is<const char*>()) {
    copyStrSafe(next.mdnsHost, sizeof(next.mdnsHost), doc["mdns_host"].as<const char*>());
  }
  if (doc["wifi_ssid"].is<const char*>()) {
    copyStrSafe(next.wifiSsid, sizeof(next.wifiSsid), doc["wifi_ssid"].as<const char*>());
  }
  if (doc["wifi_pass"].is<const char*>()) {
    const char* p = doc["wifi_pass"].as<const char*>();
    if (p && p[0] != '\0') {
      copyStrSafe(next.wifiPass, sizeof(next.wifiPass), p);
    }
  }
  if (doc["auto_water_enabled"].is<bool>()) {
    next.autoWaterEnabled = doc["auto_water_enabled"].as<bool>();
  }
  if (doc["use_water_level_switch"].is<bool>()) {
    next.useWaterLevelSwitch = doc["use_water_level_switch"].as<bool>();
  }
  if (doc["moisture_threshold_pct"].is<int>()) {
    next.moistureThresholdPct = static_cast<uint8_t>(doc["moisture_threshold_pct"].as<int>());
  }
  if (doc["pump_duration_sec"].is<int>()) {
    next.pumpDurationSec = static_cast<uint8_t>(doc["pump_duration_sec"].as<int>());
  }
  if (doc["sample_interval_sec"].is<int>()) {
    next.sampleIntervalSec = static_cast<uint16_t>(doc["sample_interval_sec"].as<int>());
  }
  if (doc["cooldown_sec"].is<int>()) {
    next.cooldownSec = static_cast<uint16_t>(doc["cooldown_sec"].as<int>());
  }
  if (doc["max_continuous_run_sec"].is<int>()) {
    next.maxContinuousRunSec = static_cast<uint8_t>(doc["max_continuous_run_sec"].as<int>());
  }
  if (doc["dry_run_max_cycles"].is<int>()) {
    next.dryRunMaxCycles = static_cast<uint8_t>(doc["dry_run_max_cycles"].as<int>());
  }
  if (doc["adc_dry_mv"].is<int>()) {
    next.adcDryMv = static_cast<uint16_t>(doc["adc_dry_mv"].as<int>());
  }
  if (doc["adc_wet_mv"].is<int>()) {
    next.adcWetMv = static_cast<uint16_t>(doc["adc_wet_mv"].as<int>());
  }
  if (doc["mqtt_enabled"].is<bool>()) {
    next.mqttEnabled = doc["mqtt_enabled"].as<bool>();
  }
  if (doc["ha_discovery_enabled"].is<bool>()) {
    next.haDiscoveryEnabled = doc["ha_discovery_enabled"].as<bool>();
  }
  if (doc["mqtt_host"].is<const char*>()) {
    copyStrSafe(next.mqttHost, sizeof(next.mqttHost), doc["mqtt_host"].as<const char*>());
  }
  if (doc["mqtt_port"].is<int>()) {
    next.mqttPort = static_cast<uint16_t>(doc["mqtt_port"].as<int>());
  }
  if (doc["mqtt_user"].is<const char*>()) {
    copyStrSafe(next.mqttUser, sizeof(next.mqttUser), doc["mqtt_user"].as<const char*>());
  }
  if (doc["mqtt_pass"].is<const char*>()) {
    const char* p = doc["mqtt_pass"].as<const char*>();
    if (p && p[0] != '\0') {
      copyStrSafe(next.mqttPass, sizeof(next.mqttPass), p);
    }
  }
  if (doc["mqtt_base_topic"].is<const char*>()) {
    copyStrSafe(next.mqttBaseTopic, sizeof(next.mqttBaseTopic),
                doc["mqtt_base_topic"].as<const char*>());
  }
  if (doc["http_enabled"].is<bool>()) {
    next.httpEnabled = doc["http_enabled"].as<bool>();
  }
  if (doc["http_mode"].is<int>()) {
    next.httpMode =
        doc["http_mode"].as<int>() == 1 ? HttpReportMode::kInfluxDbV2 : HttpReportMode::kJsonWebhook;
  }
  if (doc["http_url"].is<const char*>()) {
    copyStrSafe(next.httpUrl, sizeof(next.httpUrl), doc["http_url"].as<const char*>());
  }
  if (doc["http_token"].is<const char*>()) {
    const char* p = doc["http_token"].as<const char*>();
    if (p && p[0] != '\0') {
      copyStrSafe(next.httpToken, sizeof(next.httpToken), p);
    }
  }
  if (doc["influx_org"].is<const char*>()) {
    copyStrSafe(next.influxOrg, sizeof(next.influxOrg), doc["influx_org"].as<const char*>());
  }
  if (doc["influx_bucket"].is<const char*>()) {
    copyStrSafe(next.influxBucket, sizeof(next.influxBucket),
                doc["influx_bucket"].as<const char*>());
  }
  if (doc["report_interval_sec"].is<int>()) {
    next.reportIntervalSec = static_cast<uint16_t>(doc["report_interval_sec"].as<int>());
  }

  sanitizeConfig(next);
  if (!hooks_.saveConfig(next)) {
    server_.send(500, "application/json", "{\"error\":\"NVS write failed\"}");
    return;
  }

  String resp = "{\"ok\":true,\"config\":";
  resp += serializePublicConfig(hooks_.getConfig());
  resp += "}";
  server_.send(200, "application/json", resp);
}

void SproutWebServer::handlePumpWater() {
  JsonDocument doc;
  uint32_t dur = hooks_.getConfig().pumpDurationSec;
  if (deserializeJson(doc, server_.arg("plain")) == DeserializationError::Ok) {
    if (doc["duration_sec"].is<int>()) {
      dur = static_cast<uint32_t>(doc["duration_sec"].as<int>());
    }
  }
  if (!hooks_.startManualWater(dur)) {
    server_.send(409, "application/json", "{\"error\":\"Pump blocked by dry-run safety lockout\"}");
    return;
  }
  server_.send(200, "application/json", "{\"ok\":true}");
}

void SproutWebServer::handlePumpStop() {
  hooks_.stopPump();
  server_.send(200, "application/json", "{\"ok\":true}");
}

void SproutWebServer::handleResetLockout() {
  hooks_.resetLockout();
  server_.send(200, "application/json", "{\"ok\":true}");
}

void SproutWebServer::handleSampleNow() {
  char buf[768];
  const TelemetrySnapshot snap = hooks_.sampleNow();
  formatStateJson(snap, buf, sizeof(buf));
  server_.send(200, "application/json", buf);
}

void SproutWebServer::handleFactoryReset() {
  const DeviceConfig fresh = hooks_.factoryReset();
  String resp = "{\"ok\":true,\"config\":";
  resp += serializePublicConfig(fresh);
  resp += "}";
  server_.send(200, "application/json", resp);
}

void SproutWebServer::handleReboot() {
  server_.send(200, "application/json", "{\"ok\":true}");
  hooks_.scheduleReboot();
}

}  // namespace sprout
