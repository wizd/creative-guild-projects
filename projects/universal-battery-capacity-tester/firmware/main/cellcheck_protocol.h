#pragma once

#include <cstddef>
#include <cstdint>

#include "cellcheck_types.h"

namespace cellcheck {

enum class HostCmdType : uint8_t {
    NONE = 0,
    START,
    STOP,
    IR_SCAN,
    SET_CURRENT,
    RESET,
};

struct HostCommand {
    HostCmdType type = HostCmdType::NONE;
    uint8_t ch = 0;  // 0 = all channels, 1..4 = specific channel
    float current_a = 0.0f;
    Chemistry chem = Chemistry::UNKNOWN;
};

/// Parse a single NDJSON line received over WebSerial (115200 baud).
/// Returns true if a valid command was decoded.
bool parse_host_command_json(const char* line, HostCommand& out);

/// Format a 4-channel NDJSON telemetry frame into `buf`.
/// Returns number of bytes written (excluding null terminator), or 0 on overflow.
size_t format_telemetry_ndjson(char* buf, size_t buf_size, uint32_t ts_ms,
                               uint8_t fan_pct, const ChannelSnapshot snapshots[kNumChannels]);

}  // namespace cellcheck
