#include "trackcam/protocol.hpp"
#include <cmath>
#include <cstdio>
#include <cstring>

namespace trackcam {

const char* ProtocolHandler::stateToString(GimbalState s) {
    switch (s) {
        case GimbalState::HOMING: return "HOMING";
        case GimbalState::IDLE: return "IDLE";
        case GimbalState::TRACKING: return "TRACKING";
        case GimbalState::PRESET_MOVE: return "PRESET_MOVE";
        case GimbalState::PRIVACY_PARKING: return "PRIVACY_PARKING";
        case GimbalState::PRIVACY_PARKED: return "PRIVACY_PARKED";
        case GimbalState::FAULT: return "FAULT";
    }
    return "UNKNOWN";
}

size_t ProtocolHandler::formatTelemetryJson(const GimbalTelemetry& t, char* out_buf, size_t out_cap) {
    if (!out_buf || out_cap == 0) return 0;
    const int n = std::snprintf(
        out_buf, out_cap,
        "{\"t\":%u,\"state\":\"%s\",\"pan\":%.2f,\"tilt\":%.2f,\"vp\":%.2f,\"vt\":%.2f,"
        "\"tp\":%.2f,\"tt\":%.2f,\"en_p\":%s,\"en_t\":%s,\"hp\":%s,\"ht\":%s,\"preset\":%u,"
        "\"rgb\":\"#%02x%02x%02x\"}",
        static_cast<unsigned>(t.tick_ms), stateToString(t.state),
        t.pan_deg, t.tilt_deg, t.pan_vel_deg_s, t.tilt_vel_deg_s,
        t.target_pan_deg, t.target_tilt_deg,
        t.pan_motor_enabled ? "true" : "false",
        t.tilt_motor_enabled ? "true" : "false",
        t.hall_pan_triggered ? "true" : "false",
        t.hall_tilt_triggered ? "true" : "false",
        static_cast<unsigned>(t.active_preset),
        static_cast<unsigned>(t.rgb.r), static_cast<unsigned>(t.rgb.g), static_cast<unsigned>(t.rgb.b));
    return (n > 0) ? static_cast<size_t>(n) : 0;
}

bool ProtocolHandler::processLine(const char* line, GimbalController& ctrl, char* out_buf, size_t out_cap) {
    if (!line || !out_buf || out_cap == 0) return false;
    size_t len = 0;
    while (len <= kMaxLineLen && line[len] != '\0') {
        ++len;
    }
    if (len == 0 || len > kMaxLineLen) {
        std::snprintf(out_buf, out_cap, "ERR LINE_LEN");
        return false;
    }

    char cmd[24] = {0};
    if (std::sscanf(line, "%23s", cmd) != 1) {
        std::snprintf(out_buf, out_cap, "ERR EMPTY");
        return false;
    }

    if (std::strcmp(cmd, "PING") == 0) {
        std::snprintf(out_buf, out_cap, "PONG TrackCamAI v2.0");
        return true;
    }
    if (std::strcmp(cmd, "STATUS") == 0) {
        formatTelemetryJson(ctrl.telemetry(), out_buf, out_cap);
        return true;
    }
    if (std::strcmp(cmd, "HOME") == 0) {
        ctrl.startHoming();
        std::snprintf(out_buf, out_cap, "OK HOME");
        return true;
    }
    if (std::strcmp(cmd, "STOP") == 0) {
        ctrl.stop();
        std::snprintf(out_buf, out_cap, "OK STOP");
        return true;
    }
    if (std::strcmp(cmd, "CLEAR_FAULT") == 0) {
        ctrl.clearFault();
        std::snprintf(out_buf, out_cap, "OK CLEAR_FAULT");
        return true;
    }
    if (std::strcmp(cmd, "TRACK") == 0) {
        float ex = 0.0f, ey = 0.0f, conf = 0.0f;
        if (std::sscanf(line, "%*s %f %f %f", &ex, &ey, &conf) != 3 ||
            !std::isfinite(ex) || !std::isfinite(ey) || !std::isfinite(conf) ||
            conf < 0.0f || conf > 1.0f) {
            std::snprintf(out_buf, out_cap, "ERR TRACK_ARGS");
            return false;
        }
        ctrl.setTrackingError(ex, ey, conf);
        std::snprintf(out_buf, out_cap, "OK TRACK");
        return true;
    }
    if (std::strcmp(cmd, "GOTO") == 0) {
        float pan = 0.0f, tilt = 0.0f;
        if (std::sscanf(line, "%*s %f %f", &pan, &tilt) != 2 ||
            !std::isfinite(pan) || !std::isfinite(tilt)) {
            std::snprintf(out_buf, out_cap, "ERR GOTO_ARGS");
            return false;
        }
        if (!ctrl.gotoAngles(pan, tilt)) {
            std::snprintf(out_buf, out_cap, "ERR GOTO_REJECTED");
            return false;
        }
        std::snprintf(out_buf, out_cap, "OK GOTO");
        return true;
    }
    if (std::strcmp(cmd, "PRESET") == 0) {
        int slot = 0;
        if (std::sscanf(line, "%*s %d", &slot) != 1 || slot < 1 || slot > 3) {
            std::snprintf(out_buf, out_cap, "ERR PRESET_SLOT");
            return false;
        }
        if (!ctrl.recallPreset(static_cast<uint8_t>(slot))) {
            std::snprintf(out_buf, out_cap, "ERR PRESET_REJECTED");
            return false;
        }
        std::snprintf(out_buf, out_cap, "OK PRESET %d", slot);
        return true;
    }
    if (std::strcmp(cmd, "SAVE_PRESET") == 0) {
        int slot = 0;
        float pan = 0.0f, tilt = 0.0f;
        if (std::sscanf(line, "%*s %d %f %f", &slot, &pan, &tilt) != 3 ||
            slot < 1 || slot > 3 || !std::isfinite(pan) || !std::isfinite(tilt)) {
            std::snprintf(out_buf, out_cap, "ERR SAVE_PRESET_ARGS");
            return false;
        }
        ctrl.savePreset(static_cast<uint8_t>(slot), pan, tilt);
        std::snprintf(out_buf, out_cap, "OK SAVE_PRESET %d", slot);
        return true;
    }
    if (std::strcmp(cmd, "PRIVACY") == 0) {
        int en = -1;
        if (std::sscanf(line, "%*s %d", &en) != 1 || (en != 0 && en != 1)) {
            std::snprintf(out_buf, out_cap, "ERR PRIVACY_ARGS");
            return false;
        }
        ctrl.setPrivacyMode(en == 1);
        std::snprintf(out_buf, out_cap, "OK PRIVACY %d", en);
        return true;
    }
    if (std::strcmp(cmd, "SET_PID") == 0) {
        float kp, ki, kd, dz, vmax, amax, jmax;
        if (std::sscanf(line, "%*s %f %f %f %f %f %f %f", &kp, &ki, &kd, &dz, &vmax, &amax, &jmax) != 7 ||
            !std::isfinite(kp) || !std::isfinite(ki) || !std::isfinite(kd) || !std::isfinite(dz) ||
            !std::isfinite(vmax) || !std::isfinite(amax) || !std::isfinite(jmax) ||
            kp < 0.0f || ki < 0.0f || kd < 0.0f || dz < 0.0f || dz > 0.25f ||
            vmax < 5.0f || amax < 10.0f || jmax < 50.0f) {
            std::snprintf(out_buf, out_cap, "ERR SET_PID_ARGS");
            return false;
        }
        PidParams p = ctrl.pidParams();
        p.kp = kp;
        p.ki = ki;
        p.kd = kd;
        p.deadzone = dz;
        p.output_limit = vmax;
        ctrl.setPidParams(p);

        MotionProfileParams m;
        m.max_vel_deg_s = vmax;
        m.max_accel_deg_s2 = amax;
        m.max_jerk_deg_s3 = jmax;
        ctrl.setMotionProfile(m);
        std::snprintf(out_buf, out_cap, "OK SET_PID");
        return true;
    }

    std::snprintf(out_buf, out_cap, "ERR UNKNOWN_CMD");
    return false;
}

} // namespace trackcam
