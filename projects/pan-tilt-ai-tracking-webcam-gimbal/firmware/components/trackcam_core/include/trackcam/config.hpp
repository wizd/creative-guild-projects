#pragma once

#include <cstdint>

namespace trackcam {

// Locked to Phase 1 mechanical/MECHANICAL_INTERFACE.json (rev 1.0.0)
struct MechanicalLimits {
    static constexpr float kPanHardMinDeg = -140.0f;
    static constexpr float kPanHardMaxDeg = 140.0f;
    static constexpr float kPanSoftMinDeg = -138.0f;
    static constexpr float kPanSoftMaxDeg = 138.0f;

    static constexpr float kTiltTrackMinDeg = -30.0f;
    static constexpr float kTiltTrackMaxDeg = 60.0f;
    static constexpr float kTiltSoftMaxDeg = 58.0f;
    static constexpr float kTiltHardMinDeg = -90.0f;
    static constexpr float kTiltPrivacyParkDeg = -90.0f;

    static constexpr float kControlHz = 200.0f;
    static constexpr float kControlDt = 1.0f / kControlHz; // 0.005 s

    // NEMA 8 (1.8 deg/step @ 1/16 microstep = 3200 steps/rev)
    static constexpr float kPanStepsPerDeg = 3200.0f / 360.0f;
    // Ø12 coaxial geared stepper (18 deg/step, 1:20 gear @ 1/16 microstep = 6400 steps/rev)
    static constexpr float kTiltStepsPerDeg = 6400.0f / 360.0f;

    // Default RMS phase current limits (5V SELV thermal & brownout budget)
    static constexpr uint16_t kPanCurrentMa = 350;
    static constexpr uint16_t kTiltCurrentMa = 180;
};

struct PidParams {
    float kp = 1.45f;           // Proportional gain (deg/s per deg error, or scaled normalized error)
    float ki = 0.08f;           // Integral gain
    float kd = 0.12f;           // Derivative damping gain
    float deadzone = 0.035f;    // Normalized FOV deadzone radius [0..0.25] (3.5% FOV)
    float deriv_alpha = 0.25f;  // PT1 low-pass filter coeff for D-term (0..1]
    float integral_limit = 20.0f;
    float output_limit = 120.0f; // Max velocity command (deg/s)
};

struct MotionProfileParams {
    float max_vel_deg_s = 110.0f;
    float max_accel_deg_s2 = 260.0f;
    float max_jerk_deg_s3 = 900.0f;
};

struct PresetSlot {
    float pan_deg = 0.0f;
    float tilt_deg = 0.0f;
};

enum class GimbalState : uint8_t {
    HOMING = 0,
    IDLE = 1,
    TRACKING = 2,
    PRESET_MOVE = 3,
    PRIVACY_PARKING = 4,
    PRIVACY_PARKED = 5,
    FAULT = 6,
};

struct RgbColor {
    uint8_t r = 0;
    uint8_t g = 0;
    uint8_t b = 0;
};

struct GimbalTelemetry {
    uint32_t tick_ms = 0;
    GimbalState state = GimbalState::IDLE;
    float pan_deg = 0.0f;
    float tilt_deg = 0.0f;
    float pan_vel_deg_s = 0.0f;
    float tilt_vel_deg_s = 0.0f;
    float pan_accel_deg_s2 = 0.0f;
    float tilt_accel_deg_s2 = 0.0f;
    float target_pan_deg = 0.0f;
    float target_tilt_deg = 0.0f;
    bool pan_motor_enabled = true;
    bool tilt_motor_enabled = true;
    bool hall_pan_triggered = false;
    bool hall_tilt_triggered = false;
    uint8_t active_preset = 0; // 0 = none, 1..3 = preset index
    RgbColor rgb{16, 185, 129};
};

} // namespace trackcam
