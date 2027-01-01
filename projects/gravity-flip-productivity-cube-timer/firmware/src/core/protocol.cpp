#include "core/protocol.hpp"

#include <array>
#include <cctype>
#include <cstdlib>
#include <sstream>

namespace studyfocus {

namespace {

std::string trim(const std::string& s) {
    size_t start = 0;
    while (start < s.size() && std::isspace(static_cast<unsigned char>(s[start]))) {
        ++start;
    }
    size_t end = s.size();
    while (end > start && std::isspace(static_cast<unsigned char>(s[end - 1]))) {
        --end;
    }
    return s.substr(start, end - start);
}

std::string configToJson(const FocusTimerFsm& fsm) {
    const auto& cfg = fsm.config();
    std::ostringstream oss;
    oss << "{\"ok\":true,\"faces\":["
        << cfg.face_minutes[0] << "," << cfg.face_minutes[1] << ","
        << cfg.face_minutes[2] << "," << cfg.face_minutes[3] << ","
        << cfg.face_minutes[4] << "," << cfg.face_minutes[5]
        << "],\"alertMode\":" << static_cast<int>(cfg.alert_mode)
        << ",\"faceDownPause\":" << (cfg.face_down_pause_enabled ? "true" : "false")
        << ",\"hardwareMute\":" << (cfg.hardware_mute_switch_on ? "true" : "false") << "}";
    return oss.str();
}

}  // namespace

std::string handleProtocolCommand(const std::string& raw_line, FocusTimerFsm& fsm, SessionStore& store) {
    const std::string line = trim(raw_line);
    if (line.empty()) {
        return "{\"ok\":false,\"error\":\"empty_command\"}";
    }

    if (line == "PING") {
        return "{\"ok\":true,\"device\":\"StudyFocus-Flip\",\"fw\":\"1.0.0\"}";
    }
    if (line == "GET_CONFIG") {
        return configToJson(fsm);
    }
    if (line == "GET_SESSIONS") {
        return store.toJson();
    }
    if (line == "CLEAR_SESSIONS") {
        store.clear();
        return "{\"ok\":true,\"cleared\":true}";
    }
    if (line == "GET_STATUS") {
        std::ostringstream oss;
        oss << "{\"ok\":true,\"state\":\"" << stateName(fsm.state())
            << "\",\"face\":\"" << faceName(fsm.activeFace())
            << "\",\"remainingMs\":" << fsm.remainingMs()
            << ",\"elapsedMs\":" << fsm.elapsedMs()
            << ",\"plannedMinutes\":" << fsm.plannedMinutes()
            << ",\"storedSessions\":" << store.count() << "}";
        return oss.str();
    }

    if (line.rfind("SET_FACES ", 0) == 0) {
        std::string arg = trim(line.substr(10));
        std::array<uint16_t, kFaceCount> mins{};
        std::stringstream ss(arg);
        std::string token;
        size_t idx = 0;
        while (std::getline(ss, token, ',')) {
            if (idx >= kFaceCount) {
                return "{\"ok\":false,\"error\":\"too_many_faces\"}";
            }
            char* endp = nullptr;
            long val = std::strtol(token.c_str(), &endp, 10);
            if (!endp || *endp != '\0' || val < 1 || val > 180) {
                return "{\"ok\":false,\"error\":\"invalid_face_minutes\"}";
            }
            mins[idx++] = static_cast<uint16_t>(val);
        }
        if (idx != kFaceCount) {
            return "{\"ok\":false,\"error\":\"expected_6_faces\"}";
        }
        fsm.setFaceMinutes(mins);
        return configToJson(fsm);
    }

    if (line.rfind("SET_MODE ", 0) == 0) {
        std::string arg = trim(line.substr(9));
        if (arg == "0") {
            fsm.setAlertMode(AlertMode::SilentHaptic);
        } else if (arg == "1") {
            fsm.setAlertMode(AlertMode::SoftBuzzer);
        } else if (arg == "2") {
            fsm.setAlertMode(AlertMode::LedFlash);
        } else {
            return "{\"ok\":false,\"error\":\"invalid_mode\"}";
        }
        return configToJson(fsm);
    }

    if (line.rfind("SET_FACEDOWN_PAUSE ", 0) == 0) {
        std::string arg = trim(line.substr(19));
        if (arg == "1" || arg == "true") {
            fsm.setFaceDownPauseEnabled(true);
        } else if (arg == "0" || arg == "false") {
            fsm.setFaceDownPauseEnabled(false);
        } else {
            return "{\"ok\":false,\"error\":\"invalid_bool\"}";
        }
        return configToJson(fsm);
    }

    return "{\"ok\":false,\"error\":\"unknown_command\"}";
}

}  // namespace studyfocus
