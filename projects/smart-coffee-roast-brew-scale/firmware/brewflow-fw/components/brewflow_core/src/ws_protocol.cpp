#include "brewflow/ws_protocol.hpp"

#include <cstdio>
#include <cstring>

namespace brewflow {

size_t format_ws_telemetry_json(const char* device_id, const TelemetrySample& sample,
                                char* out_buf, size_t buf_size) {
  if (!out_buf || buf_size == 0) {
    return 0;
  }
  const char* id = (device_id && device_id[0] != '\0') ? device_id : "brewflow-01";
  const int n = std::snprintf(
      out_buf, buf_size,
      "{\"type\":\"telemetry\",\"deviceId\":\"%s\",\"tsMs\":%u,\"weightG\":%.1f,"
      "\"rawWeightG\":%.2f,\"flowRateGps\":%.1f,\"timerMs\":%u,\"state\":\"%s\","
      "\"batteryPct\":%u,\"batteryMv\":%u,\"charging\":%s,\"stable\":%s,\"overload\":%s}",
      id,
      static_cast<unsigned>(sample.ts_ms),
      sample.display_weight_g,
      sample.raw_weight_g,
      sample.flow_rate_gps,
      static_cast<unsigned>(sample.timer_ms),
      brew_state_name(sample.state),
      static_cast<unsigned>(sample.battery_pct),
      static_cast<unsigned>(sample.battery_mv),
      sample.charging ? "true" : "false",
      sample.stable ? "true" : "false",
      sample.overload ? "true" : "false");
  if (n < 0) {
    out_buf[0] = '\0';
    return 0;
  }
  return static_cast<size_t>(n) < buf_size ? static_cast<size_t>(n) : (buf_size - 1);
}

CommandAction parse_ws_command_json(const char* json_str) {
  if (!json_str) {
    return CommandAction::NONE;
  }
  if (std::strstr(json_str, "\"tare\"") != nullptr) {
    return CommandAction::TARE;
  }
  if (std::strstr(json_str, "\"timer_toggle\"") != nullptr) {
    return CommandAction::TIMER_TOGGLE;
  }
  if (std::strstr(json_str, "\"timer_reset\"") != nullptr) {
    return CommandAction::TIMER_RESET;
  }
  if (std::strstr(json_str, "\"arm_auto\"") != nullptr) {
    return CommandAction::ARM_AUTO;
  }
  return CommandAction::NONE;
}

}  // namespace brewflow
