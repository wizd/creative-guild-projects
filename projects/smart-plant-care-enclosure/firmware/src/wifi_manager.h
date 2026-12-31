#pragma once

#include <cstdint>

#include "config_model.h"

namespace sprout {

class WifiManager {
 public:
  void begin(const DeviceConfig& cfg);
  void applyConfig(const DeviceConfig& cfg);
  void loop(uint32_t nowMs);

  bool isConnected() const;
  bool isApActive() const { return apActive_; }
  int32_t rssi() const;
  const char* ipString() const { return ipBuf_; }
  const char* deviceId() const { return deviceId_; }
  uint64_t currentEpochSec() const;

 private:
  void startSta();
  void startFallbackAp();
  void startMdns();
  void updateIpString();

  DeviceConfig cfg_{};
  char deviceId_[24] = "sprout80";
  char apSsid_[32] = "Sprout80-Setup";
  char ipBuf_[20] = "0.0.0.0";

  bool apActive_ = false;
  bool mdnsStarted_ = false;
  bool ntpConfigured_ = false;
  bool staAttempted_ = false;
  uint32_t staConnectStartMs_ = 0;
  uint32_t lastReconnectMs_ = 0;
};

}  // namespace sprout
