#include "wifi_portal.h"
#include "board_config.h"
#include "config_store.h"
#include "portal_html.h"
#include "ui_renderer.h"

#ifdef ARDUINO
#include <Arduino.h>
#include <ArduinoJson.h>
#include <DNSServer.h>
#include <WebServer.h>
#include <WiFi.h>
#include <cstring>

namespace {

void copyField(char* dst, size_t n, const String& src) {
  if (!dst || n == 0) return;
  String trimmed = src;
  trimmed.trim();
  std::strncpy(dst, trimmed.c_str(), n - 1);
  dst[n - 1] = '\0';
}

String buildApSsid() {
  uint64_t mac = ESP.getEfuseMac();
  char suffix[8];
  std::snprintf(suffix, sizeof(suffix), "%04X", static_cast<unsigned>((mac >> 32) & 0xFFFF));
  return String(AP_SSID_PREFIX) + suffix;
}

} // namespace

bool runCaptivePortal(AppConfig& cfg, Canvas296x128& canvas, EpdDriver296& epd) {
  const bool isZh = (std::strncmp(cfg.lang, "en", 2) != 0);
  const String apSsid = buildApSsid();
  const IPAddress apIp(192, 168, 4, 1);
  const IPAddress netMask(255, 255, 255, 0);

  WiFi.persistent(false);
  WiFi.mode(WIFI_AP_STA); // AP_STA allows scanning nearby WiFi while serving portal
  WiFi.softAPConfig(apIp, apIp, netMask);
  WiFi.softAP(apSsid.c_str());

  // Render setup instructions onto the e-ink display right away, then hibernate EPD
  ui::renderPortalScreen(canvas, apSsid.c_str(), apIp.toString().c_str(), isZh);
  if (epd.begin()) {
    epd.display(canvas, cfg.rotate180);
    epd.hibernate();
  }

  DNSServer dnsServer;
  dnsServer.setErrorReplyCode(DNSReplyCode::NoError);
  dnsServer.start(53, "*", apIp);

  WebServer server(80);
  bool savedAndDone = false;
  uint32_t lastActivityMs = millis();

  auto touchActivity = [&]() { lastActivityMs = millis(); };

  auto sendPortalPage = [&]() {
    touchActivity();
    server.sendHeader("Cache-Control", "no-store, no-cache, must-revalidate");
    server.send_P(200, "text/html; charset=utf-8", PORTAL_INDEX_HTML);
  };

  auto redirectToPortal = [&]() {
    touchActivity();
    server.sendHeader("Location", String("http://") + apIp.toString() + "/", true);
    server.send(302, "text/plain", "");
  };

  server.on("/", HTTP_GET, sendPortalPage);

  // iOS / macOS / Android / Windows / Firefox captive portal probe endpoints
  server.on("/hotspot-detect.html", HTTP_GET, sendPortalPage);
  server.on("/library/test/success.html", HTTP_GET, sendPortalPage);
  server.on("/generate_204", HTTP_GET, redirectToPortal);
  server.on("/gen_204", HTTP_GET, redirectToPortal);
  server.on("/connecttest.txt", HTTP_GET, redirectToPortal);
  server.on("/ncsi.txt", HTTP_GET, redirectToPortal);
  server.on("/canonical.html", HTTP_GET, redirectToPortal);
  server.on("/fwlink", HTTP_GET, redirectToPortal);

  // Current sanitized config (never expose saved passwords or API keys in plaintext)
  server.on("/api/config", HTTP_GET, [&]() {
    touchActivity();
    JsonDocument doc;
    doc["fw"] = DAYBREAK_FW_VERSION;
    doc["ssid"] = cfg.wifiSsid;
    doc["provider"] = static_cast<uint8_t>(cfg.provider);
    doc["hasKey"] = (cfg.apiKey[0] != '\0');
    doc["qhost"] = cfg.qweatherHost;
    doc["city"] = cfg.cityDisplay;
    doc["loc"] = cfg.locationQuery;
    doc["lang"] = cfg.lang;
    doc["refm"] = cfg.refreshMinutes;
    doc["tz"] = cfg.tzOffsetHours;
    doc["vcal"] = cfg.vbatCalibFactor;
    doc["nslp"] = cfg.nightSleepEnabled;
    doc["rot180"] = cfg.rotate180;
    String json;
    serializeJson(doc, json);
    server.send(200, "application/json", json);
  });

  // Scan nearby 2.4GHz WiFi networks
  server.on("/api/scan", HTTP_GET, [&]() {
    touchActivity();
    int n = WiFi.scanNetworks(false, false);
    JsonDocument doc;
    JsonArray arr = doc.to<JsonArray>();
    for (int i = 0; i < n && i < 15; ++i) {
      String s = WiFi.SSID(i);
      if (s.isEmpty()) continue;
      JsonObject obj = arr.add<JsonObject>();
      obj["ssid"] = s;
      obj["rssi"] = WiFi.RSSI(i);
      obj["open"] = (WiFi.encryptionType(i) == WIFI_AUTH_OPEN);
    }
    WiFi.scanDelete();
    String json;
    serializeJson(doc, json);
    server.send(200, "application/json", json);
  });

  // Save configuration and exit portal
  server.on("/api/save", HTTP_POST, [&]() {
    touchActivity();
    int prov = server.arg("provider").toInt();
    if (prov < 0 || prov > 2) prov = 0;
    cfg.provider = static_cast<WeatherProvider>(prov);

    String ssid = server.arg("ssid");
    ssid.trim();
    if (cfg.provider != PROVIDER_DEMO && ssid.isEmpty() && cfg.wifiSsid[0] == '\0') {
      server.send(400, "text/plain; charset=utf-8", "请输入 WiFi 名称 (SSID)，或切换为离线演示模式");
      return;
    }
    if (!ssid.isEmpty()) {
      copyField(cfg.wifiSsid, sizeof(cfg.wifiSsid), ssid);
    }

    String pass = server.arg("pass");
    if (!pass.isEmpty()) {
      copyField(cfg.wifiPass, sizeof(cfg.wifiPass), pass);
    }

    String apiKey = server.arg("apiKey");
    apiKey.trim();
    if (!apiKey.isEmpty()) {
      copyField(cfg.apiKey, sizeof(cfg.apiKey), apiKey);
    }

    if (server.hasArg("qhost") && !server.arg("qhost").isEmpty()) {
      copyField(cfg.qweatherHost, sizeof(cfg.qweatherHost), server.arg("qhost"));
    }
    if (server.hasArg("city")) {
      copyField(cfg.cityDisplay, sizeof(cfg.cityDisplay), server.arg("city"));
    }
    if (server.hasArg("loc")) {
      copyField(cfg.locationQuery, sizeof(cfg.locationQuery), server.arg("loc"));
    }
    if (server.hasArg("lang")) {
      copyField(cfg.lang, sizeof(cfg.lang), server.arg("lang"));
    }

    int refm = server.arg("refm").toInt();
    if (refm >= MIN_REFRESH_MINUTES && refm <= MAX_REFRESH_MINUTES) {
      cfg.refreshMinutes = static_cast<uint16_t>(refm);
    }

    int tz = server.arg("tz").toInt();
    if (tz >= -12 && tz <= 14) {
      cfg.tzOffsetHours = static_cast<int8_t>(tz);
    }

    float vcal = server.arg("vcal").toFloat();
    if (vcal >= 0.70f && vcal <= 1.30f) {
      cfg.vbatCalibFactor = vcal;
    }

    cfg.nightSleepEnabled = (server.arg("nslp") == "1");
    cfg.rotate180 = (server.arg("rot180") == "1");
    cfg.configured = true;

    configSave(cfg);
    server.send(200, "text/plain; charset=utf-8", "配置已保存！设备将在 2 秒后连接 WiFi 并刷新墨水屏。");
    savedAndDone = true;
  });

  // Render Phase 1 enclosure alignment test border pattern on demand
  server.on("/api/align", HTTP_POST, [&]() {
    touchActivity();
    ui::renderAlignmentScreen(canvas);
    if (epd.begin()) {
      epd.display(canvas, cfg.rotate180);
      epd.hibernate();
    }
    server.send(200, "text/plain; charset=utf-8", "已刷新 296×128 四边红框对位图案，请对照 Phase 1 前盖窗口定位！");
  });

  // Factory reset NVS
  server.on("/api/reset", HTTP_POST, [&]() {
    touchActivity();
    configFactoryReset();
    configSetDefaults(cfg);
    server.send(200, "text/plain; charset=utf-8", "已清除已保存配置，请刷新页面重新填写。");
  });

  server.onNotFound(redirectToPortal);
  server.begin();

  // Blink onboard LED gently while portal is active
  pinMode(PIN_STATUS_LED, OUTPUT);
  uint32_t lastBlinkMs = millis();
  bool ledState = false;

  while (!savedAndDone && (millis() - lastActivityMs < PORTAL_TIMEOUT_MS)) {
    dnsServer.processNextRequest();
    server.handleClient();

    if (millis() - lastBlinkMs >= 600) {
      lastBlinkMs = millis();
      ledState = !ledState;
      digitalWrite(PIN_STATUS_LED, ledState ? LOW : HIGH);
    }
    delay(10);
  }

  // Give browser time to receive HTTP 200 response before shutting down AP
  if (savedAndDone) {
    uint32_t flushEnd = millis() + 1200;
    while (millis() < flushEnd) {
      server.handleClient();
      delay(10);
    }
  }

  digitalWrite(PIN_STATUS_LED, HIGH); // LED OFF
  server.stop();
  dnsServer.stop();
  WiFi.softAPdisconnect(true);
  WiFi.mode(WIFI_OFF);
  return savedAndDone;
}

#endif // ARDUINO
