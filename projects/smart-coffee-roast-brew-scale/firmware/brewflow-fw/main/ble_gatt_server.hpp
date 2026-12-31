#pragma once

#include <functional>

#include "brewflow/types.hpp"

namespace brewflow {

using CommandCallback = std::function<void(CommandAction)>;

class BleGattServer {
 public:
  void init(CommandCallback on_cmd);
  void notify_telemetry(const TelemetrySample& sample);
  bool is_connected() const { return connected_; }

 private:
  bool connected_ = false;
};

}  // namespace brewflow
