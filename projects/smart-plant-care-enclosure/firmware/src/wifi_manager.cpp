#include "wifi_manager.h"

#include <ESPmDNS.h>
#include <WiFi.h>
#include <cstdio>
#include <ctime>

namespace sprout {

namespace {
constexpr uint32_t kStaFallbackMs = 25000UL;
constexpr uint32_t kStaRetryIntervalMs = 60000UL;
}  // namespace

void WifiManager::begin(const DeviceConfig& cfg) {
  const uint64_t mac = ESP.getEfuseMac();
  const uint16_t suffix = static_cast<uint16_t>((mac >> 32) & 0xFFFFU);
  std::snprintf(deviceId_, sizeof(deviceId_), "sprout80_%04x", static_cast<unsigned>(suffix));
  std::snprintf(apSsid_, sizeof(apSsid_), "Sprout80-%04X", static_cast<unsigned>(suffix));

  WiFi.persistent(false);
  WiFi.setAutoReconnect(true);
  applyConfig(cfg);
}

void WifiManager::applyConfig(const DeviceConfig& cfg) {
  cfg_ = cfg;
  sanitizeConfig(cfg_);
  mdnsStarted_ = false;

  if (cfg_.wifiSsid[0] != '\0') {
    startSta();
  } else {
    startFallbackAp();
  }
}

void WifiManager::startSta() {
  apActive_ = false;
  staAttempted_ = true;
  staConnectStartMs_ = millis();
  WiFi.mode(WIFI_STA);
  WiFi.setHostname(cfg_.mdnsHost);
  WiFi.begin(cfg_.wifiSsid, cfg_.wifiPass);
  updateIpString();
}

void WifiManager::startFallbackAp() {
  if (cfg_.wifiSsid[0] != '\0') {
    WiFi.mode(WIFI_AP_STA);
  } else {
    WiFi.mode(WIFI_AP);
  }
  WiFi.softAP(apSsid_);
  apActive_ = true;
  startMdns();
  updateIpString();
}

void WifiManager::startMdns() {
  if (mdnsStarted_) {
    return;
  }
  MDNS.end();
  if (MDNS.begin(cfg_.mdnsHost)) {
    MDNS.addService("http", "tcp", 80);
    mdnsStarted_ = true;
  }
}

void WifiManager::loop(uint32_t nowMs) {
  const bool connected = (WiFi.status() == WL_CONNECTED);
  if (connected) {
    if (apActive_) {
      WiFi.softAPdisconnect(true);
      WiFi.mode(WIFI_STA);
      apActive_ = false;
    }
    if (!mdnsStarted_) {
      startMdns();
    }
    if (!ntpConfigured_) {
      configTime(8 * 3600, 0, "ntp.aliyun.com", "pool.ntp.org");
      ntpConfigured_ = true;
    }
    updateIpString();
    return;
  }

  // Fallback to SoftAP setup portal if STA does not connect within 25s.
  if (staAttempted_ && !apActive_ && (nowMs - staConnectStartMs_) >= kStaFallbackMs) {
    startFallbackAp();
    lastReconnectMs_ = nowMs;
  }

  // Periodically retry STA in background when credentials exist.
  if (cfg_.wifiSsid[0] != '\0' && apActive_ && (nowMs - lastReconnectMs_) >= kStaRetryIntervalMs) {
    lastReconnectMs_ = nowMs;
    WiFi.begin(cfg_.wifiSsid, cfg_.wifiPass);
  }

  updateIpString();
}

bool WifiManager::isConnected() const { return WiFi.status() == WL_CONNECTED; }

int32_t WifiManager::rssi() const { return isConnected() ? WiFi.RSSI() : 0; }

void WifiManager::updateIpString() {
  IPAddress ip = isConnected() ? WiFi.localIP() : (apActive_ ? WiFi.softAPIP() : IPAddress(0, 0, 0, 0));
  std::snprintf(ipBuf_, sizeof(ipBuf_), "%u.%u.%u.%u", ip[0], ip[1], ip[2], ip[3]);
}

uint64_t WifiManager::currentEpochSec() const {
  const time_t now = std::time(nullptr);
  // Treat epoch > 2023-01-01 as valid NTP-synced time.
  if (now > 1672531200) {
    return static_cast<uint64_t>(now);
  }
  return 0;
}

}  // namespace sprout
