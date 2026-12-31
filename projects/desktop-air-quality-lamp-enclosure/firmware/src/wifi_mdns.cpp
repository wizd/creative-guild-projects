#include "wifi_mdns.h"

#include <ESPmDNS.h>
#include <WiFi.h>
#include <time.h>

#include "config.h"

namespace airlight {

namespace {
constexpr uint32_t kMinValidEpoch = 1700000000U;
}

void WifiMdnsManager::begin(const AppConfig& cfg, NtpSyncedCallback on_ntp_synced) {
  on_ntp_synced_ = on_ntp_synced;
  hostname_ = cfg.hostname.isEmpty() ? String(AIRLIGHT_DEFAULT_HOSTNAME) : cfg.hostname;
  ssid_ = cfg.wifi_ssid;
  password_ = cfg.wifi_password;

  uint8_t mac[6] = {};
  WiFi.macAddress(mac);
  char suffix[8];
  snprintf(suffix, sizeof(suffix), "%02X%02X", mac[4], mac[5]);
  ap_ssid_ = String(AIRLIGHT_AP_PREFIX) + suffix;

  WiFi.setHostname(hostname_.c_str());

  if (ssid_.isEmpty()) {
    startPortal();
  } else {
    startSta();
  }
}

void WifiMdnsManager::reconfigure(const AppConfig& cfg) {
  const bool creds_changed = (ssid_ != cfg.wifi_ssid) || (password_ != cfg.wifi_password);
  const bool host_changed = (hostname_ != cfg.hostname);
  hostname_ = cfg.hostname.isEmpty() ? String(AIRLIGHT_DEFAULT_HOSTNAME) : cfg.hostname;
  ssid_ = cfg.wifi_ssid;
  password_ = cfg.wifi_password;

  if (creds_changed) {
    if (ssid_.isEmpty()) {
      startPortal();
    } else {
      startSta();
    }
  } else if (host_changed && isStaConnected()) {
    MDNS.end();
    mdns_started_ = false;
    startMdnsAndNtp();
  }
}

void WifiMdnsManager::startSta() {
  if (ap_active_) {
    dns_server_.stop();
    WiFi.softAPdisconnect(true);
    ap_active_ = false;
  }
  WiFi.mode(WIFI_STA);
  WiFi.setHostname(hostname_.c_str());
  WiFi.setAutoReconnect(true);
  WiFi.begin(ssid_.c_str(), password_.c_str());
  sta_connecting_ = true;
  mdns_started_ = false;
  connect_start_ms_ = millis();
  Serial.printf("[WiFi] Connecting to '%s'...\n", ssid_.c_str());
}

void WifiMdnsManager::startPortal() {
  sta_connecting_ = false;
  mdns_started_ = false;
  WiFi.disconnect(true);
  WiFi.mode(WIFI_AP_STA);
  IPAddress ap_ip(192, 168, 4, 1);
  IPAddress mask(255, 255, 255, 0);
  WiFi.softAPConfig(ap_ip, ap_ip, mask);
  WiFi.softAP(ap_ssid_.c_str());
  dns_server_.start(53, "*", ap_ip);
  ap_active_ = true;
  last_retry_ms_ = millis();
  Serial.printf("[WiFi] AP Portal active: SSID=%s IP=192.168.4.1\n", ap_ssid_.c_str());
}

void WifiMdnsManager::startMdnsAndNtp() {
  if (!mdns_started_) {
    if (MDNS.begin(hostname_.c_str())) {
      MDNS.addService("http", "tcp", 80);
      MDNS.addServiceTxt("http", "tcp", "model", AIRLIGHT_MODEL);
      MDNS.addServiceTxt("http", "tcp", "version", AIRLIGHT_VERSION);
      mdns_started_ = true;
      Serial.printf("[mDNS] Ready at http://%s.local (IP: %s)\n",
                    hostname_.c_str(), WiFi.localIP().toString().c_str());
    }
  }
  // Sync UTC+8 / UTC epoch via reliable global + CN NTP pools
  configTime(0, 0, "ntp.aliyun.com", "pool.ntp.org", "time.cloudflare.com");
}

void WifiMdnsManager::loop() {
  if (ap_active_) {
    dns_server_.processNextRequest();
    // If STA credentials exist, periodically retry STA in background.
    if (!ssid_.isEmpty() && (millis() - last_retry_ms_ > WIFI_RECONNECT_INTERVAL_MS)) {
      last_retry_ms_ = millis();
      WiFi.begin(ssid_.c_str(), password_.c_str());
    }
    if (!ssid_.isEmpty() && WiFi.status() == WL_CONNECTED) {
      dns_server_.stop();
      WiFi.softAPdisconnect(true);
      WiFi.mode(WIFI_STA);
      ap_active_ = false;
      startMdnsAndNtp();
    }
    return;
  }

  if (WiFi.status() == WL_CONNECTED) {
    sta_connecting_ = false;
    if (!mdns_started_) {
      startMdnsAndNtp();
    }
    if (!ntp_synced_) {
      time_t now = time(nullptr);
      if (static_cast<uint32_t>(now) >= kMinValidEpoch) {
        ntp_synced_ = true;
        Serial.printf("[NTP] Synced epoch=%lu\n", static_cast<unsigned long>(now));
        if (on_ntp_synced_) {
          on_ntp_synced_(millis() / 1000UL, static_cast<uint32_t>(now));
        }
      }
    }
  } else if (sta_connecting_) {
    if (millis() - connect_start_ms_ > WIFI_CONNECT_TIMEOUT_MS) {
      Serial.println("[WiFi] Connect timeout; falling back to SoftAP setup portal.");
      startPortal();
    }
  } else if (!ssid_.isEmpty() && (millis() - last_retry_ms_ > WIFI_RECONNECT_INTERVAL_MS)) {
    last_retry_ms_ = millis();
    Serial.println("[WiFi] Connection lost; retrying STA...");
    WiFi.reconnect();
  }
}

bool WifiMdnsManager::isStaConnected() const {
  return WiFi.status() == WL_CONNECTED;
}

String WifiMdnsManager::ipAddress() const {
  if (isStaConnected()) return WiFi.localIP().toString();
  if (ap_active_) return WiFi.softAPIP().toString();
  return "0.0.0.0";
}

int32_t WifiMdnsManager::rssi() const {
  return isStaConnected() ? WiFi.RSSI() : 0;
}

uint32_t WifiMdnsManager::currentTimestampSec() const {
  if (ntp_synced_) {
    time_t now = time(nullptr);
    if (static_cast<uint32_t>(now) >= kMinValidEpoch) {
      return static_cast<uint32_t>(now);
    }
  }
  return millis() / 1000UL;
}

}  // namespace airlight
