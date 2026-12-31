#include "protocol.hpp"

#include <charconv>
#include <cstdio>
#include <string>
#include "minipsu_config.hpp"

namespace minipsu {

namespace {

std::string_view trim_ws(std::string_view sv) {
    while (!sv.empty() && (sv.front() == ' ' || sv.front() == '\t' || sv.front() == '\r' || sv.front() == '\n')) {
        sv.remove_prefix(1);
    }
    while (!sv.empty() && (sv.back() == ' ' || sv.back() == '\t' || sv.back() == '\r' || sv.back() == '\n')) {
        sv.remove_suffix(1);
    }
    return sv;
}

bool parse_uint(std::string_view sv, uint32_t& out) {
    if (sv.empty()) {
        return false;
    }
    uint32_t val = 0;
    const auto res = std::from_chars(sv.data(), sv.data() + sv.size(), val);
    if (res.ec != std::errc() || res.ptr != sv.data() + sv.size()) {
        return false;
    }
    out = val;
    return true;
}

}  // namespace

ParsedCommand parse_command_line(std::string_view line) {
    ParsedCommand cmd{};
    const std::string_view s = trim_ws(line);
    if (s.empty()) {
        cmd.error = "empty";
        return cmd;
    }

    if (s == "PING") {
        cmd.type = CommandType::kPing;
        return cmd;
    }
    if (s == "CLEAR_FAULT") {
        cmd.type = CommandType::kClearFault;
        return cmd;
    }
    if (s == "RESET_ENERGY") {
        cmd.type = CommandType::kResetEnergy;
        return cmd;
    }
    if (s == "OUT ON") {
        cmd.type = CommandType::kOutput;
        cmd.output_on = true;
        return cmd;
    }
    if (s == "OUT OFF") {
        cmd.type = CommandType::kOutput;
        cmd.output_on = false;
        return cmd;
    }

    if (s.starts_with("PRESET ")) {
        uint32_t idx = 0;
        if (!parse_uint(trim_ws(s.substr(7)), idx) || idx >= 5u) {
            cmd.error = "preset_out_of_range";
            return cmd;
        }
        cmd.type = CommandType::kPreset;
        cmd.preset_index = static_cast<uint8_t>(idx);
        return cmd;
    }

    if (s.starts_with("SET ")) {
        std::string_view rest = trim_ws(s.substr(4));
        const size_t sp = rest.find(' ');
        if (sp == std::string_view::npos) {
            cmd.error = "missing_current_arg";
            return cmd;
        }
        const std::string_view tok_v = trim_ws(rest.substr(0, sp));
        const std::string_view tok_i = trim_ws(rest.substr(sp + 1));
        if (!tok_v.starts_with("V=") || !tok_i.starts_with("I=")) {
            cmd.error = "bad_set_syntax";
            return cmd;
        }
        uint32_t v_mv = 0;
        uint32_t i_ma = 0;
        if (!parse_uint(tok_v.substr(2), v_mv) || !parse_uint(tok_i.substr(2), i_ma)) {
            cmd.error = "invalid_number";
            return cmd;
        }
        if (v_mv < kMinVoltageMv || v_mv > kMaxVoltageMv) {
            cmd.error = "voltage_out_of_range";
            return cmd;
        }
        if (i_ma < kMinCurrentMa || i_ma > kMaxCurrentMa) {
            cmd.error = "current_out_of_range";
            return cmd;
        }
        cmd.type = CommandType::kSet;
        cmd.voltage_mv = static_cast<uint16_t>(v_mv);
        cmd.current_ma = static_cast<uint16_t>(i_ma);
        return cmd;
    }

    cmd.error = "unknown_command";
    return cmd;
}

std::string format_telemetry_json(const TelemetryFrame& f) {
    char buf[256];
    const double temp_c = static_cast<double>(f.temp_deci_c) / 10.0;
    const int n = std::snprintf(
        buf,
        sizeof(buf),
        "{\"t\":%u,\"vs\":%u,\"vo\":%u,\"is\":%u,\"io\":%d,\"p\":%u,"
        "\"mah\":%.2f,\"wh\":%.4f,\"vin\":%u,\"tc\":%.1f,\"mode\":\"%s\","
        "\"fault\":%u,\"out\":%u,\"preset\":%d}\n",
        f.timestamp_ms,
        static_cast<unsigned>(f.v_set_mv),
        static_cast<unsigned>(f.v_out_mv),
        static_cast<unsigned>(f.i_set_ma),
        static_cast<int>(f.i_out_ma),
        static_cast<unsigned>(f.p_out_mw),
        f.energy_mah,
        f.energy_wh,
        static_cast<unsigned>(f.v_in_mv),
        temp_c,
        mode_to_string(f.mode),
        static_cast<unsigned>(f.fault_mask),
        f.output_enabled ? 1u : 0u,
        static_cast<int>(f.active_preset));
    if (n <= 0) {
        return "{}\n";
    }
    return std::string(buf, static_cast<size_t>(n));
}

std::string format_ack_json(const char* cmd, bool ok, const char* detail) {
    char buf[192];
    int n = 0;
    if (detail != nullptr) {
        n = std::snprintf(
            buf,
            sizeof(buf),
            "{\"ack\":\"%s\",\"ok\":%s,\"detail\":\"%s\",\"fw\":\"%s\"}\n",
            cmd,
            ok ? "true" : "false",
            detail,
            kFirmwareVersion);
    } else {
        n = std::snprintf(
            buf,
            sizeof(buf),
            "{\"ack\":\"%s\",\"ok\":%s,\"fw\":\"%s\"}\n",
            cmd,
            ok ? "true" : "false",
            kFirmwareVersion);
    }
    return n > 0 ? std::string(buf, static_cast<size_t>(n)) : "{}\n";
}

}  // namespace minipsu
