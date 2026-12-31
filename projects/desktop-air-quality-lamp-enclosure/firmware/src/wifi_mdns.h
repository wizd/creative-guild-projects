#pragma once

#include <Arduino.h>
#include <DNSServer.h>

#include "config_store.h"

namespace airlight {

class WifiMdnsManager {
 public:
  using NtpSyncedCallback = void (*)(uint32_t uptime_s, uint32_t epoch_s);

  void begin(const AppConfig& cfg, NtpSyncedCallback on_ntp_synced = nullptr);
  void reconfigure(const AppConfig& cfg);
  void loop();

  void startPortal();

  bool isStaConnected() const;
  bool isApActive() const { return ap_active_; }
  bool isTimeSynced() const { return ntp_synced_; }
  String ipAddress() const;
  String apSsid() const { return ap_ssid_; }
  int32_t rssi() const;
  uint32_t currentTimestampSec() const;

 private:
  void startSta();
  void startMdnsAndNtp();

  String hostname_ = AIRLIGHT_DEFAULT_HOSTNAME;
  String ssid_;
  String password_;
  String ap_ssid_;
  bool ap_active_ = false;
  bool mdns_started_ = false;
  bool ntp_synced_ = false;
  bool sta_connecting_ = false;
  uint32_t connect_start_ms_ = 0;
  uint32_t last_retry_ms_ = 0;

  DNSServer dns_server_;
  NtpSyncedCallback on_ntp_synced_ = nullptr;
};

}  // namespace airlight
