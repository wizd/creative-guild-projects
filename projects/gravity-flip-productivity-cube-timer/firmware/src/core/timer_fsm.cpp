#include "core/timer_fsm.hpp"

#include <algorithm>

namespace studyfocus {

const char* stateName(TimerState state) {
    switch (state) {
        case TimerState::Idle:     return "IDLE";
        case TimerState::Running:  return "RUNNING";
        case TimerState::Paused:   return "PAUSED";
        case TimerState::Alerting: return "ALERTING";
        case TimerState::Sleep:    return "SLEEP";
        default:                   return "UNKNOWN";
    }
}

FocusTimerFsm::FocusTimerFsm(TimerConfig cfg) {
    setConfig(cfg);
}

void FocusTimerFsm::setConfig(const TimerConfig& cfg) {
    cfg_ = cfg;
    for (auto& m : cfg_.face_minutes) {
        m = std::clamp<uint16_t>(m, 1, 180);
    }
}

void FocusTimerFsm::setFaceMinutes(const std::array<uint16_t, kFaceCount>& mins) {
    for (uint8_t i = 0; i < kFaceCount; ++i) {
        cfg_.face_minutes[i] = std::clamp<uint16_t>(mins[i], 1, 180);
    }
}

void FocusTimerFsm::startFace(CubeFace face, uint32_t now_ms) {
    const uint8_t idx = static_cast<uint8_t>(face);
    if (idx >= kFaceCount) {
        return;
    }
    active_face_ = face;
    planned_minutes_ = cfg_.face_minutes[idx];
    remaining_ms_ = static_cast<uint32_t>(planned_minutes_) * 60u * 1000u;
    elapsed_ms_ = 0;
    state_ = TimerState::Running;
    last_tick_ms_ = now_ms;
    state_entered_ms_ = now_ms;
}

void FocusTimerFsm::emitSessionIfEligible(uint64_t epoch_sec, bool completed) {
    if (!on_session_end_ || active_face_ == CubeFace::Unknown) {
        return;
    }
    const uint32_t elapsed_sec = elapsed_ms_ / 1000u;
    if (completed || elapsed_sec >= cfg_.min_logged_elapsed_sec) {
        CompletedSessionEvent ev{};
        ev.end_epoch_sec = epoch_sec;
        ev.face = active_face_;
        ev.planned_minutes = planned_minutes_;
        ev.elapsed_seconds = completed ? (static_cast<uint32_t>(planned_minutes_) * 60u) : elapsed_sec;
        ev.completed = completed;
        on_session_end_(ev);
    }
}

AlertOutputs FocusTimerFsm::buildAlertOutputs(bool is_transition_click, bool is_completion_alert) const {
    AlertOutputs out{};
    out.display_on = (state_ != TimerState::Sleep && !(state_ == TimerState::Paused && cfg_.face_down_pause_enabled));

    if (is_transition_click) {
        out.haptic_pulse = true;
        out.haptic_effect_id = 1;  // Crisp LRA click (DRV2605L Strong Click 100%)
        if (cfg_.alert_mode == AlertMode::LedFlash) {
            out.led_flash = true;
            out.led_rgb = 0xF59E0B;  // Warm amber
        }
        return out;
    }

    if (is_completion_alert) {
        // Every mode includes subtle LRA feedback unless user wants pure visual
        out.haptic_pulse = true;
        out.haptic_effect_id = 14;  // Strong buzz 100%
        if (cfg_.alert_mode == AlertMode::SoftBuzzer && !cfg_.hardware_mute_switch_on) {
            out.buzzer_active = true;
            out.buzzer_freq_hz = 4000;
        }
        if (cfg_.alert_mode == AlertMode::LedFlash) {
            out.led_flash = true;
            out.led_rgb = 0x10B981;  // Emerald completion pulse
        }
    }

    return out;
}

AlertOutputs FocusTimerFsm::onFaceLocked(CubeFace face, uint32_t now_ms, uint64_t epoch_sec) {
    if (face == CubeFace::Unknown) {
        return buildAlertOutputs(false, false);
    }

    // Wake from sleep immediately
    if (state_ == TimerState::Sleep) {
        state_ = TimerState::Idle;
        state_entered_ms_ = now_ms;
    }

    // Face-down (-Z) instant pause while actively running a non--Z face
    if (face == CubeFace::NegZ && cfg_.face_down_pause_enabled) {
        if (state_ == TimerState::Running && active_face_ != CubeFace::NegZ) {
            state_ = TimerState::Paused;
            state_entered_ms_ = now_ms;
            AlertOutputs out = buildAlertOutputs(true, false);
            out.haptic_effect_id = 10;  // Double click pause confirmation
            out.display_on = false;     // Screen faces desk -> power save
            return out;
        }
        if (state_ == TimerState::Alerting) {
            state_ = TimerState::Idle;
            state_entered_ms_ = now_ms;
            return buildAlertOutputs(true, false);
        }
    }

    // Resuming from Paused by flipping back to the previously active face
    if (state_ == TimerState::Paused && face == active_face_) {
        state_ = TimerState::Running;
        last_tick_ms_ = now_ms;
        state_entered_ms_ = now_ms;
        return buildAlertOutputs(true, false);
    }

    // Flipping to a new face while Running or Paused logs partial progress if >= min_logged_elapsed_sec
    if ((state_ == TimerState::Running || state_ == TimerState::Paused) && face != active_face_) {
        emitSessionIfEligible(epoch_sec, false);
    }

    // Start new countdown on the locked face
    startFace(face, now_ms);
    return buildAlertOutputs(true, false);
}

AlertOutputs FocusTimerFsm::tick(uint32_t now_ms, uint64_t epoch_sec) {
    const uint32_t dt = (now_ms >= last_tick_ms_) ? (now_ms - last_tick_ms_) : 0u;
    last_tick_ms_ = now_ms;

    if (state_ == TimerState::Running) {
        if (dt >= remaining_ms_) {
            elapsed_ms_ += remaining_ms_;
            remaining_ms_ = 0;
            state_ = TimerState::Alerting;
            state_entered_ms_ = now_ms;
            emitSessionIfEligible(epoch_sec, true);
            return buildAlertOutputs(false, true);
        }
        remaining_ms_ -= dt;
        elapsed_ms_ += dt;
        return buildAlertOutputs(false, false);
    }

    if (state_ == TimerState::Alerting) {
        if ((now_ms - state_entered_ms_) >= cfg_.alert_duration_ms) {
            state_ = TimerState::Idle;
            state_entered_ms_ = now_ms;
            return buildAlertOutputs(false, false);
        }
        return buildAlertOutputs(false, true);
    }

    if (state_ == TimerState::Idle || state_ == TimerState::Paused) {
        if ((now_ms - state_entered_ms_) >= cfg_.idle_sleep_timeout_ms) {
            state_ = TimerState::Sleep;
            state_entered_ms_ = now_ms;
        }
    }

    return buildAlertOutputs(false, false);
}

AlertOutputs FocusTimerFsm::onButtonPress(uint32_t now_ms) {
    if (state_ == TimerState::Alerting) {
        state_ = TimerState::Idle;
        state_entered_ms_ = now_ms;
        return buildAlertOutputs(true, false);
    }
    if (state_ == TimerState::Running) {
        state_ = TimerState::Paused;
        state_entered_ms_ = now_ms;
        return buildAlertOutputs(true, false);
    }
    if (state_ == TimerState::Paused) {
        state_ = TimerState::Running;
        last_tick_ms_ = now_ms;
        state_entered_ms_ = now_ms;
        return buildAlertOutputs(true, false);
    }
    if (state_ == TimerState::Sleep) {
        state_ = TimerState::Idle;
        state_entered_ms_ = now_ms;
        return buildAlertOutputs(true, false);
    }
    return buildAlertOutputs(false, false);
}

}  // namespace studyfocus
