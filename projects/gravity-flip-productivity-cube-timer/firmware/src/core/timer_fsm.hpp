#pragma once

#include "core/orientation.hpp"

#include <array>
#include <cstdint>
#include <functional>

namespace studyfocus {

enum class TimerState : uint8_t {
    Idle = 0,
    Running = 1,
    Paused = 2,
    Alerting = 3,
    Sleep = 4
};

enum class AlertMode : uint8_t {
    SilentHaptic = 0,   // LRA linear resonant actuator only (library-safe)
    SoftBuzzer = 1,     // Gentle 4kHz passive buzzer + LRA (obeys hardware mute switch)
    LedFlash = 2        // Subtle WS2812B warm breathing flash + LRA
};

struct AlertOutputs {
    bool haptic_pulse{false};
    uint8_t haptic_effect_id{0};   // DRV2605L ROM effect ID (1=strong click, 47=buzz, 14=strong buzz)
    bool buzzer_active{false};
    uint16_t buzzer_freq_hz{0};
    bool led_flash{false};
    uint32_t led_rgb{0};
    bool display_on{true};
};

struct TimerConfig {
    std::array<uint16_t, kFaceCount> face_minutes{5, 10, 15, 25, 45, 60};
    AlertMode alert_mode{AlertMode::SilentHaptic};
    bool face_down_pause_enabled{true};
    bool hardware_mute_switch_on{false};
    uint32_t alert_duration_ms{6000};
    uint32_t idle_sleep_timeout_ms{120000};
    uint32_t min_logged_elapsed_sec{60};
};

struct CompletedSessionEvent {
    uint64_t end_epoch_sec{0};
    CubeFace face{CubeFace::Unknown};
    uint16_t planned_minutes{0};
    uint32_t elapsed_seconds{0};
    bool completed{false};
};

const char* stateName(TimerState state);

class FocusTimerFsm {
public:
    using SessionCallback = std::function<void(const CompletedSessionEvent&)>;

    explicit FocusTimerFsm(TimerConfig cfg = {});

    void setSessionCallback(SessionCallback cb) { on_session_end_ = std::move(cb); }
    void setConfig(const TimerConfig& cfg);
    const TimerConfig& config() const { return cfg_; }

    void setFaceMinutes(const std::array<uint16_t, kFaceCount>& mins);
    void setAlertMode(AlertMode mode) { cfg_.alert_mode = mode; }
    void setHardwareMuteSwitch(bool muted) { cfg_.hardware_mute_switch_on = muted; }
    void setFaceDownPauseEnabled(bool enabled) { cfg_.face_down_pause_enabled = enabled; }

    /**
     * Called whenever OrientationTracker locks a new stable face (after 400ms).
     */
    AlertOutputs onFaceLocked(CubeFace face, uint32_t now_ms, uint64_t epoch_sec);

    /**
     * Periodic tick (e.g. every 50-100ms). Advances countdown, alerts, and sleep timeout.
     */
    AlertOutputs tick(uint32_t now_ms, uint64_t epoch_sec);

    /**
     * Tactile user button short press: dismiss alert, pause/resume, or wake from sleep.
     */
    AlertOutputs onButtonPress(uint32_t now_ms);

    TimerState state() const { return state_; }
    CubeFace activeFace() const { return active_face_; }
    uint32_t remainingMs() const { return remaining_ms_; }
    uint32_t elapsedMs() const { return elapsed_ms_; }
    uint16_t plannedMinutes() const { return planned_minutes_; }

private:
    void startFace(CubeFace face, uint32_t now_ms);
    void emitSessionIfEligible(uint64_t epoch_sec, bool completed);
    AlertOutputs buildAlertOutputs(bool is_transition_click, bool is_completion_alert) const;

    TimerConfig cfg_;
    TimerState state_{TimerState::Idle};
    CubeFace active_face_{CubeFace::Unknown};
    uint16_t planned_minutes_{0};
    uint32_t remaining_ms_{0};
    uint32_t elapsed_ms_{0};
    uint32_t last_tick_ms_{0};
    uint32_t state_entered_ms_{0};
    SessionCallback on_session_end_;
};

}  // namespace studyfocus
