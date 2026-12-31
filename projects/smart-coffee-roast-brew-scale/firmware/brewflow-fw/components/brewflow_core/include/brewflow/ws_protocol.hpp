#pragma once

#include <cstddef>
#include <string>

#include "brewflow/types.hpp"

namespace brewflow {

// Zero-dependency JSON serializer for ESP32 -> BrewFlow WebSocket /ws telemetry.
size_t format_ws_telemetry_json(const char* device_id, const TelemetrySample& sample,
                                char* out_buf, size_t buf_size);

// Lightweight parser for incoming WebSocket command JSON payloads.
CommandAction parse_ws_command_json(const char* json_str);

}  // namespace brewflow
