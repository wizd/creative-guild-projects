#include "cellcheck_protocol.h"

#include <cstdio>
#include <cstdlib>
#include <cstring>

namespace cellcheck {

namespace {

bool extract_json_str(const char* json, const char* key, char* out, size_t out_len) {
    char pattern[32];
    std::snprintf(pattern, sizeof(pattern), "\"%s\"", key);
    const char* p = std::strstr(json, pattern);
    if (!p) return false;
    p = std::strchr(p + std::strlen(pattern), ':');
    if (!p) return false;
    ++p;
    while (*p == ' ' || *p == '\t') ++p;
    if (*p != '"') return false;
    ++p;
    size_t i = 0;
    while (*p && *p != '"' && i + 1 < out_len) {
        out[i++] = *p++;
    }
    out[i] = '\0';
    return *p == '"';
}

bool extract_json_int(const char* json, const char* key, int& out) {
    char pattern[32];
    std::snprintf(pattern, sizeof(pattern), "\"%s\"", key);
    const char* p = std::strstr(json, pattern);
    if (!p) return false;
    p = std::strchr(p + std::strlen(pattern), ':');
    if (!p) return false;
    ++p;
    while (*p == ' ' || *p == '\t') ++p;
    char* end = nullptr;
    const long val = std::strtol(p, &end, 10);
    if (end == p) return false;
    out = static_cast<int>(val);
    return true;
}

}  // namespace

bool parse_host_command_json(const char* line, HostCommand& out) {
    out = HostCommand{};
    if (!line || line[0] == '\0') return false;

    char cmd_str[24] = {};
    if (!extract_json_str(line, "cmd", cmd_str, sizeof(cmd_str))) {
        return false;
    }

    if (std::strcmp(cmd_str, "START") == 0) {
        out.type = HostCmdType::START;
    } else if (std::strcmp(cmd_str, "STOP") == 0) {
        out.type = HostCmdType::STOP;
    } else if (std::strcmp(cmd_str, "IR_SCAN") == 0) {
        out.type = HostCmdType::IR_SCAN;
    } else if (std::strcmp(cmd_str, "SET_CURRENT") == 0) {
        out.type = HostCmdType::SET_CURRENT;
    } else if (std::strcmp(cmd_str, "RESET") == 0) {
        out.type = HostCmdType::RESET;
    } else {
        return false;
    }

    int ch = 0;
    if (extract_json_int(line, "ch", ch)) {
        if (ch < 0 || ch > kNumChannels) return false;
        out.ch = static_cast<uint8_t>(ch);
    }

    int i_ma = 0;
    if (extract_json_int(line, "i_ma", i_ma) && i_ma > 0) {
        out.current_a = static_cast<float>(i_ma) / 1000.0f;
    }

    char chem_str[24] = {};
    if (extract_json_str(line, "chem", chem_str, sizeof(chem_str))) {
        if (std::strcmp(chem_str, "AUTO") != 0) {
            out.chem = str_to_chemistry(chem_str);
        }
    }
    return true;
}

size_t format_telemetry_ndjson(char* buf, size_t buf_size, uint32_t ts_ms,
                               uint8_t fan_pct, const ChannelSnapshot snapshots[kNumChannels]) {
    if (!buf || buf_size < 64) return 0;
    int off = std::snprintf(
        buf, buf_size,
        "{\"type\":\"telemetry\",\"ts_ms\":%u,\"fan_pct\":%u,\"channels\":[",
        static_cast<unsigned>(ts_ms), static_cast<unsigned>(fan_pct));
    if (off < 0 || static_cast<size_t>(off) >= buf_size) return 0;

    for (int i = 0; i < kNumChannels; ++i) {
        const auto& s = snapshots[i];
        const int v_mv = static_cast<int>(s.voltage_v * 1000.0f + (s.voltage_v >= 0 ? 0.5f : -0.5f));
        const int i_ma = static_cast<int>(s.current_a * 1000.0f + 0.5f);
        const int t_ma = static_cast<int>(s.target_current_a * 1000.0f + 0.5f);
        int n = std::snprintf(
            buf + off, buf_size - static_cast<size_t>(off),
            "%s{\"ch\":%u,\"state\":\"%s\",\"chem\":\"%s\",\"v_mv\":%d,"
            "\"i_ma\":%d,\"target_ma\":%d,\"ir_mohm\":%.1f,\"mah\":%.1f,"
            "\"wh\":%.3f,\"temp_c\":%.1f,\"elapsed_ms\":%u,\"grade\":\"%s\"}",
            (i > 0) ? "," : "",
            static_cast<unsigned>(s.ch),
            state_to_str(s.state),
            chemistry_to_str(s.chem),
            v_mv, i_ma, t_ma,
            static_cast<double>(s.ir_mohm),
            static_cast<double>(s.capacity_mah),
            static_cast<double>(s.energy_wh),
            static_cast<double>(s.temp_c),
            static_cast<unsigned>(s.elapsed_ms),
            grade_to_str(s.grade));
        if (n < 0 || static_cast<size_t>(off + n) >= buf_size) return 0;
        off += n;
    }

    int tail = std::snprintf(buf + off, buf_size - static_cast<size_t>(off), "]}\n");
    if (tail < 0 || static_cast<size_t>(off + tail) >= buf_size) return 0;
    return static_cast<size_t>(off + tail);
}

}  // namespace cellcheck
