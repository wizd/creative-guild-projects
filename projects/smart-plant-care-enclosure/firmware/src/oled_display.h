#pragma once

#include <Adafruit_SSD1306.h>

#include "config_model.h"
#include "telemetry_format.h"

namespace sprout {

class OledDisplay {
 public:
  bool begin();
  void renderSplash(const char* version);
  void renderStatus(const TelemetrySnapshot& snap, const DeviceConfig& cfg);
  bool isAvailable() const { return available_; }

 private:
  Adafruit_SSD1306 display_{128, 64, &Wire, -1};
  bool available_ = false;
};

}  // namespace sprout
