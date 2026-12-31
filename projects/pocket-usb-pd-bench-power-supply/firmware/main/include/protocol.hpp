#pragma once

#include <cstddef>
#include <cstdint>
#include <string>
#include <string_view>
#include "minipsu_types.hpp"

namespace minipsu {

enum class CommandType : uint8_t {
    kInvalid = 0,
    kSet,
    kOutput,
    kPreset,
    kClearFault,
    kResetEnergy,
    kPing,
};

struct ParsedCommand {
    CommandType type = CommandType::kInvalid;
    uint16_t voltage_mv = 0;
    uint16_t current_ma = 0;
    bool output_on = false;
    uint8_t preset_index = 0;
    const char* error = nullptr;
};

ParsedCommand parse_command_line(std::string_view line);

std::string format_telemetry_json(const TelemetryFrame& frame);

std::string format_ack_json(const char* cmd, bool ok, const char* detail = nullptr);

}  // namespace minipsu
