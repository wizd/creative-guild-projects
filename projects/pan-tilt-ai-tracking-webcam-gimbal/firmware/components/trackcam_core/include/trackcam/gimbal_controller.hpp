#pragma once

#include <array>
#include <cstdint>
#include "trackcam/config.hpp"
#include "trackcam/pid_controller.hpp"
#include "trackcam/s_curve_planner.hpp"

namespace trackcam {

/**
 * Top-level 2-Axis TrackCam AI Gimbal State Machine & Safety Supervisor.
 * Coordinates:
 *   - 200 Hz smooth PID face tracking + S-curve velocity/position profiling
 *   - 3 customizable one-click presets (1: Face, 2: Whiteboard, 3: Desk Top-Down)
 *   - Hardware button double-click (<=400 ms) -> Privacy Bow-Down (-90 deg) + Tilt driver disable
 *   - Hall-effect homing & unexpected limit collision fault guard
 *   - 6-LED Front Status RGB Ring indicator state
 */
class GimbalController {
public:
    static constexpr uint32_t kDoubleClickWindowMs = 400;
    static constexpr uint32_t kButtonDebounceMs = 25;
    static constexpr uint32_t kTrackingLossTimeoutMs = 900;

    GimbalController();

    void setPidParams(const PidParams& params);
    void setMotionProfile(const MotionProfileParams& profile);
    const PidParams& pidParams() const { return pan_pid_.params(); }
    const MotionProfileParams& motionProfile() const { return profile_; }

    // Commands
    void startHoming();
    void stop();
    void clearFault();
    void setTrackingError(float err_x_norm, float err_y_norm, float confidence);
    bool gotoAngles(float pan_deg, float tilt_deg);
    bool recallPreset(uint8_t slot_1_to_3);
    bool savePreset(uint8_t slot_1_to_3, float pan_deg, float tilt_deg);
    void setPrivacyMode(bool enable);

    // Hardware inputs (sampled at 200 Hz)
    void updateHallSensors(bool pan_hall_active, bool tilt_hall_active);
    void updatePrivacyButton(bool button_pressed);

    // Advance control loop by 1 tick (5 ms @ 200 Hz)
    GimbalTelemetry tick(float dt_s = MechanicalLimits::kControlDt);

    const PresetSlot& preset(uint8_t slot_1_to_3) const;
    GimbalState state() const { return state_; }
    const GimbalTelemetry& telemetry() const { return last_telemetry_; }

private:
    PidController pan_pid_;
    PidController tilt_pid_;
    MotionProfileParams profile_;
    SCurvePlanner pan_planner_;
    SCurvePlanner tilt_planner_;

    std::array<PresetSlot, 3> presets_;
    GimbalState state_ = GimbalState::IDLE;

    uint32_t tick_ms_ = 0;
    float target_pan_deg_ = 0.0f;
    float target_tilt_deg_ = 0.0f;
    uint8_t active_preset_ = 1;

    // Tracking inputs
    float track_err_x_ = 0.0f;
    float track_err_y_ = 0.0f;
    float track_conf_ = 0.0f;
    uint32_t last_track_ms_ = 0;

    // Motor power flags
    bool pan_enabled_ = true;
    bool tilt_enabled_ = true;

    // Hall sensors & homing progress
    bool hall_pan_ = false;
    bool hall_tilt_ = false;
    bool pan_homed_ = false;
    bool tilt_homed_ = false;

    // Button debounce & double-click FSM
    bool raw_btn_prev_ = false;
    bool debounced_btn_ = false;
    uint32_t btn_stable_ms_ = 0;
    uint8_t pending_clicks_ = 0;
    uint32_t first_click_ms_ = 0;

    GimbalTelemetry last_telemetry_{};

    void updateTiltLimitsForState();
    RgbColor computeRgbForState() const;
};

} // namespace trackcam
