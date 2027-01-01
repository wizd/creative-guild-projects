#pragma once

#include <cstddef>
#include <cstdint>
#include "trackcam/gimbal_controller.hpp"

namespace trackcam {

/**
 * Bounded zero-allocation ASCII/JSON protocol for USB-CDC & WebSerial (115200 bps).
 * Supported commands:
 *   PING
 *   TRACK <err_x> <err_y> <conf>
 *   GOTO <pan_deg> <tilt_deg>
 *   PRESET <1|2|3>
 *   SAVE_PRESET <1|2|3> <pan_deg> <tilt_deg>
 *   PRIVACY <0|1>
 *   HOME
 *   SET_PID <kp> <ki> <kd> <deadzone> <max_vel> <max_accel> <max_jerk>
 *   STOP
 *   CLEAR_FAULT
 *   STATUS
 */
class ProtocolHandler {
public:
    static constexpr size_t kMaxLineLen = 192;

    /**
     * Execute one newline-stripped command line against controller.
     * Writes response into out_buf (always NUL-terminated).
     * Returns true on valid command, false on malformed/out-of-range input.
     */
    static bool processLine(const char* line, GimbalController& ctrl, char* out_buf, size_t out_cap);

    /**
     * Format current gimbal telemetry as compact JSON line for WebSerial dashboard.
     */
    static size_t formatTelemetryJson(const GimbalTelemetry& t, char* out_buf, size_t out_cap);

    static const char* stateToString(GimbalState s);
};

} // namespace trackcam
