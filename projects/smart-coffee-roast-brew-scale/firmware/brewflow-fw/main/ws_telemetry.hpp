#pragma once

#include <functional>

#include "brewflow/types.hpp"

namespace brewflow {

class WsTelemetryClient {
 public:
  void init(const char* ws_uri, const char* device_id, std::function<void(CommandAction)> on_cmd);
  void publish(const TelemetrySample& sample);
  bool is_connected() const { return connected_; }

 private:
  const char* device_id_ = "brewflow-01";
  void* client_ = nullptr;
  bool connected_ = false;
};

}  // namespace brewflow
