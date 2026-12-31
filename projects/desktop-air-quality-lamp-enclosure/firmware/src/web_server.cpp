#include "web_server.h"

#include <ArduinoJson.h>

#include "config.h"
#include "web_assets.h"

namespace airlight {

AirlightWebServer::AirlightWebServer(
    AppConfig& config,
    RuntimeState& state,
    HistoryBuffer& history,
    WifiMdnsManager& wifi,
    MqttTelemetryClient& mqtt)
    : config_(config),
      state_(state),
      history_(history),
      wifi_(wifi),
      mqtt_(mqtt) {}

void AirlightWebServer::begin() {
  server_.on("/", HTTP_GET, [this]() { handleRoot(); });
  server_.on("/api/status", HTTP_GET, [this]() { handleStatus(); });
  server_.on("/api/history", HTTP_GET, [this]() { handleHistory(); });
  server_.on("/api/config", HTTP_GET, [this]() { handleGetConfig(); });
  server_.on("/api/config", HTTP_POST, [this]() { handlePostConfig(); });
  server_.on("/api/led/test", HTTP_POST, [this]() { handleLedTest(); });
  server_.on("/api/reboot", HTTP_POST, [this]() { handleReboot(); });
  server_.onNotFound([this]() { handleNotFound(); });
  server_.begin();
  Serial.println("[HTTP] Web dashboard server listening on port 80");
}

void AirlightWebServer::handleClient() {
  server_.handleClient();
}

void AirlightWebServer::handleRoot() {
  server_.sendHeader("Content-Encoding", "gzip");
  server_.sendHeader("Cache-Control", "no-cache");
  server_.send_P(
      200,
      "text/html; charset=utf-8",
      reinterpret_cast<const char*>(WEB_INDEX_HTML_GZ),
      WEB_INDEX_HTML_GZ_LEN);
}

void AirlightWebServer::handleStatus() {
  JsonDocument doc;
  doc["timestamp"] = wifi_.currentTimestampSec();
  doc["uptime_s"] = millis() / 1000UL;
  doc["standard"] = standardCode(config_.standard);

  doc["pm1_0"] = state_.reading.pm1_0_atm;
  doc["pm2_5"] = state_.reading.pm2_5_atm;
  doc["pm10"] = state_.reading.pm10_atm;

  doc["aqi"] = state_.aqi_active.aqi;
  doc["aqi_cn"] = state_.aqi_cn.aqi;
  doc["aqi_us"] = state_.aqi_us.aqi;
  doc["iaqi_pm25_cn"] = state_.aqi_cn.iaqi_pm25;
  doc["iaqi_pm10_cn"] = state_.aqi_cn.iaqi_pm10;
  doc["iaqi_pm25_us"] = state_.aqi_us.iaqi_pm25;
  doc["iaqi_pm10_us"] = state_.aqi_us.iaqi_pm10;
  doc["band"] = bandCode(state_.aqi_active.band);
  doc["primary"] = pollutantName(state_.aqi_active.primary);

  JsonObject led = doc["led"].to<JsonObject>();
  led["enabled"] = config_.led_enabled;
  led["brightness"] = config_.brightness;
  led["effect"] = state_.last_led_frame.effect;
  JsonArray rgb = led["rgb"].to<JsonArray>();
  rgb.add(state_.last_led_frame.base_color.r);
  rgb.add(state_.last_led_frame.base_color.g);
  rgb.add(state_.last_led_frame.base_color.b);
  led["test_mode"] = state_.led_test_band < 0
                         ? "auto"
                         : bandCode(static_cast<AqiBand>(state_.led_test_band));
  led["est_current_ma"] = state_.last_led_frame.est_current_ma;

  JsonObject sensor = doc["sensor"].to<JsonObject>();
  sensor["ok"] = state_.sensor_ok;
  sensor["valid_frames"] = state_.valid_frames;
  sensor["error_frames"] = state_.error_frames;

  JsonObject wifi = doc["wifi"].to<JsonObject>();
  wifi["connected"] = wifi_.isStaConnected();
  wifi["ap_mode"] = wifi_.isApActive();
  wifi["ssid"] = wifi_.isApActive() ? wifi_.apSsid() : config_.wifi_ssid;
  wifi["ip"] = wifi_.ipAddress();
  wifi["rssi"] = wifi_.rssi();

  JsonObject mqtt = doc["mqtt"].to<JsonObject>();
  mqtt["enabled"] = mqtt_.isEnabled();
  mqtt["connected"] = mqtt_.isConnected();

  JsonObject dev = doc["device"].to<JsonObject>();
  dev["model"] = AIRLIGHT_MODEL;
  dev["version"] = AIRLIGHT_VERSION;
  dev["hostname"] = config_.hostname;

  String out;
  serializeJson(doc, out);
  server_.send(200, "application/json", out);
}

void AirlightWebServer::handleHistory() {
  const String range = server_.hasArg("range") ? server_.arg("range") : "24h";
  uint32_t range_sec = 86400U;
  if (range == "1h") {
    range_sec = 3600U;
  } else if (range == "6h") {
    range_sec = 21600U;
  }

  static HistoryBucket buf[HistoryBuffer::kCapacity + 1];
  const size_t n = history_.queryRange(range_sec, buf, HistoryBuffer::kCapacity + 1);

  String out;
  out.reserve(n * 68 + 96);
  out += "{\"range\":\"";
  out += (range == "1h" || range == "6h") ? range : "24h";
  out += "\",\"bucket_s\":";
  out += String(HISTORY_BUCKET_SEC);
  out += ",\"points\":[";

  for (size_t i = 0; i < n; ++i) {
    if (i > 0) out += ',';
    char item[96];
    snprintf(
        item,
        sizeof(item),
        "{\"t\":%lu,\"pm1\":%u,\"pm25\":%u,\"pm10\":%u,\"aqi_cn\":%u,\"aqi_us\":%u}",
        static_cast<unsigned long>(buf[i].timestamp_s),
        buf[i].pm1_0,
        buf[i].pm2_5,
        buf[i].pm10,
        buf[i].aqi_cn,
        buf[i].aqi_us);
    out += item;
  }
  out += "]}";
  server_.send(200, "application/json", out);
}

void AirlightWebServer::handleGetConfig() {
  JsonDocument doc;
  doc["hostname"] = config_.hostname;
  doc["wifi_ssid"] = config_.wifi_ssid;
  doc["has_wifi_password"] = !config_.wifi_password.isEmpty();
  doc["standard"] = standardCode(config_.standard);
  doc["led_enabled"] = config_.led_enabled;
  doc["brightness"] = config_.brightness;
  doc["mqtt_enabled"] = config_.mqtt_enabled;
  doc["mqtt_host"] = config_.mqtt_host;
  doc["mqtt_port"] = config_.mqtt_port;
  doc["mqtt_user"] = config_.mqtt_user;
  doc["has_mqtt_password"] = !config_.mqtt_password.isEmpty();
  doc["mqtt_topic"] = config_.mqtt_topic;
  doc["mqtt_interval"] = config_.mqtt_interval;
  doc["ha_discovery"] = config_.ha_discovery;

  String out;
  serializeJson(doc, out);
  server_.send(200, "application/json", out);
}

void AirlightWebServer::handlePostConfig() {
  JsonDocument doc;
  DeserializationError err = deserializeJson(doc, server_.arg("plain"));
  if (err) {
    server_.send(400, "application/json", "{\"ok\":false,\"error\":\"invalid_json\"}");
    return;
  }

  bool network_changed = false;
  bool mqtt_changed = false;

  if (doc["standard"].is<const char*>()) {
    const String s = doc["standard"].as<String>();
    config_.standard = (s == "us") ? AqiStandard::US_EPA : AqiStandard::CN_HJ633;
    state_.aqi_active = (config_.standard == AqiStandard::CN_HJ633) ? state_.aqi_cn : state_.aqi_us;
  }
  if (doc["led_enabled"].is<bool>()) {
    config_.led_enabled = doc["led_enabled"].as<bool>();
  }
  if (doc["brightness"].is<int>()) {
    int b = doc["brightness"].as<int>();
    if (b < 0) b = 0;
    if (b > 255) b = 255;
    config_.brightness = static_cast<uint8_t>(b);
  }
  if (doc["hostname"].is<const char*>()) {
    String h = doc["hostname"].as<String>();
    h.trim();
    if (!h.isEmpty() && h != config_.hostname) {
      config_.hostname = h.substring(0, 32);
      network_changed = true;
    }
  }
  if (doc["wifi_ssid"].is<const char*>()) {
    String ssid = doc["wifi_ssid"].as<String>();
    ssid.trim();
    if (!ssid.isEmpty() && ssid != config_.wifi_ssid) {
      config_.wifi_ssid = ssid.substring(0, 32);
      network_changed = true;
    }
  }
  if (doc["wifi_password"].is<const char*>()) {
    String pass = doc["wifi_password"].as<String>();
    if (!pass.isEmpty()) {
      config_.wifi_password = pass.substring(0, 64);
      network_changed = true;
    }
  }
  if (doc["mqtt_enabled"].is<bool>()) {
    bool en = doc["mqtt_enabled"].as<bool>();
    if (en != config_.mqtt_enabled) {
      config_.mqtt_enabled = en;
      mqtt_changed = true;
    }
  }
  if (doc["mqtt_host"].is<const char*>()) {
    String mh = doc["mqtt_host"].as<String>();
    mh.trim();
    if (mh != config_.mqtt_host) {
      config_.mqtt_host = mh.substring(0, 64);
      mqtt_changed = true;
    }
  }
  if (doc["mqtt_port"].is<int>()) {
    int p = doc["mqtt_port"].as<int>();
    if (p >= 1 && p <= 65535 && static_cast<uint16_t>(p) != config_.mqtt_port) {
      config_.mqtt_port = static_cast<uint16_t>(p);
      mqtt_changed = true;
    }
  }
  if (doc["mqtt_user"].is<const char*>()) {
    String mu = doc["mqtt_user"].as<String>();
    if (mu != config_.mqtt_user) {
      config_.mqtt_user = mu.substring(0, 32);
      mqtt_changed = true;
    }
  }
  if (doc["mqtt_password"].is<const char*>()) {
    String mp = doc["mqtt_password"].as<String>();
    if (!mp.isEmpty()) {
      config_.mqtt_password = mp.substring(0, 64);
      mqtt_changed = true;
    }
  }
  if (doc["mqtt_topic"].is<const char*>()) {
    String mt = doc["mqtt_topic"].as<String>();
    mt.trim();
    if (!mt.isEmpty() && mt != config_.mqtt_topic) {
      config_.mqtt_topic = mt.substring(0, 48);
      mqtt_changed = true;
    }
  }
  if (doc["mqtt_interval"].is<int>()) {
    int iv = doc["mqtt_interval"].as<int>();
    if (iv < 5) iv = 5;
    if (iv > 3600) iv = 3600;
    if (static_cast<uint16_t>(iv) != config_.mqtt_interval) {
      config_.mqtt_interval = static_cast<uint16_t>(iv);
      mqtt_changed = true;
    }
  }
  if (doc["ha_discovery"].is<bool>()) {
    bool ha = doc["ha_discovery"].as<bool>();
    if (ha != config_.ha_discovery) {
      config_.ha_discovery = ha;
      mqtt_changed = true;
    }
  }

  saveConfig(config_);
  server_.send(200, "application/json", "{\"ok\":true}");

  if (network_changed) {
    wifi_.reconfigure(config_);
  }
  if (mqtt_changed) {
    mqtt_.reconfigure(config_);
  }
}

void AirlightWebServer::handleLedTest() {
  JsonDocument doc;
  DeserializationError err = deserializeJson(doc, server_.arg("plain"));
  if (err || !doc["mode"].is<const char*>()) {
    server_.send(400, "application/json", "{\"ok\":false,\"error\":\"invalid_mode\"}");
    return;
  }

  const String mode = doc["mode"].as<String>();
  if (mode == "auto") {
    state_.led_test_band = -1;
  } else if (mode == "good") {
    state_.led_test_band = static_cast<int8_t>(AqiBand::Good);
  } else if (mode == "moderate") {
    state_.led_test_band = static_cast<int8_t>(AqiBand::Moderate);
  } else if (mode == "light") {
    state_.led_test_band = static_cast<int8_t>(AqiBand::Light);
  } else if (mode == "medium") {
    state_.led_test_band = static_cast<int8_t>(AqiBand::Medium);
  } else if (mode == "heavy") {
    state_.led_test_band = static_cast<int8_t>(AqiBand::Heavy);
  } else {
    server_.send(400, "application/json", "{\"ok\":false,\"error\":\"unknown_mode\"}");
    return;
  }

  server_.send(200, "application/json", "{\"ok\":true}");
}

void AirlightWebServer::handleReboot() {
  server_.send(200, "application/json", "{\"ok\":true,\"rebooting\":true}");
  state_.reboot_requested = true;
  state_.reboot_at_ms = millis() + 400UL;
}

void AirlightWebServer::handleNotFound() {
  if (wifi_.isApActive()) {
    // Captive portal redirect for phone setup
    server_.sendHeader("Location", "http://192.168.4.1/", true);
    server_.send(302, "text/plain", "");
    return;
  }
  server_.send(404, "application/json", "{\"error\":\"not_found\"}");
}

}  // namespace airlight
