#include "trackcam/gimbal_controller.hpp"
#include <algorithm>
#include <cmath>

namespace trackcam {

GimbalController::GimbalController()
    : pan_pid_(PidParams{}),
      tilt_pid_(PidParams{}),
      profile_(MotionProfileParams{}),
      pan_planner_(MechanicalLimits::kPanSoftMinDeg, MechanicalLimits::kPanSoftMaxDeg, profile_),
      tilt_planner_(MechanicalLimits::kTiltTrackMinDeg, MechanicalLimits::kTiltSoftMaxDeg, profile_) {
    // 3 default one-click presets: 1=Face Center, 2=Whiteboard, 3=Desk Top-Down
    presets_[0] = PresetSlot{0.0f, 0.0f};
    presets_[1] = PresetSlot{45.0f, 12.0f};
    presets_[2] = PresetSlot{0.0f, -28.0f};
    last_telemetry_.state = state_;
    last_telemetry_.rgb = computeRgbForState();
}

void GimbalController::setPidParams(const PidParams& params) {
    pan_pid_.setParams(params);
    tilt_pid_.setParams(params);
}

void GimbalController::setMotionProfile(const MotionProfileParams& profile) {
    profile_ = profile;
    pan_planner_.setProfile(profile);
    tilt_planner_.setProfile(profile);
}

void GimbalController::updateTiltLimitsForState() {
    if (state_ == GimbalState::PRIVACY_PARKING || state_ == GimbalState::PRIVACY_PARKED) {
        tilt_planner_.setLimits(MechanicalLimits::kTiltHardMinDeg, MechanicalLimits::kTiltSoftMaxDeg);
    } else {
        // Strictly prevent normal tracking or presets from diving below -30 deg into privacy travel
        tilt_planner_.setLimits(MechanicalLimits::kTiltTrackMinDeg, MechanicalLimits::kTiltSoftMaxDeg);
    }
}

void GimbalController::startHoming() {
    pan_enabled_ = true;
    tilt_enabled_ = true;
    pan_homed_ = false;
    tilt_homed_ = false;
    pan_pid_.reset();
    tilt_pid_.reset();
    state_ = GimbalState::HOMING;
    tilt_planner_.setLimits(MechanicalLimits::kTiltHardMinDeg, MechanicalLimits::kTiltSoftMaxDeg);
}

void GimbalController::stop() {
    pan_pid_.reset();
    tilt_pid_.reset();
    target_pan_deg_ = pan_planner_.position();
    target_tilt_deg_ = tilt_planner_.position();
    if (state_ != GimbalState::FAULT && state_ != GimbalState::PRIVACY_PARKED) {
        state_ = GimbalState::IDLE;
    }
}

void GimbalController::clearFault() {
    if (state_ == GimbalState::FAULT) {
        pan_enabled_ = true;
        tilt_enabled_ = true;
        pan_pid_.reset();
        tilt_pid_.reset();
        state_ = GimbalState::IDLE;
        updateTiltLimitsForState();
    }
}

void GimbalController::setTrackingError(float err_x_norm, float err_y_norm, float confidence) {
    if (state_ == GimbalState::FAULT || state_ == GimbalState::HOMING ||
        state_ == GimbalState::PRIVACY_PARKING || state_ == GimbalState::PRIVACY_PARKED) {
        return;
    }
    if (!std::isfinite(err_x_norm) || !std::isfinite(err_y_norm) || !std::isfinite(confidence)) {
        return;
    }
    track_err_x_ = std::clamp(err_x_norm, -1.5f, 1.5f);
    track_err_y_ = std::clamp(err_y_norm, -1.5f, 1.5f);
    track_conf_ = std::clamp(confidence, 0.0f, 1.0f);
    last_track_ms_ = tick_ms_;
    if (track_conf_ >= 0.25f) {
        pan_enabled_ = true;
        tilt_enabled_ = true;
        active_preset_ = 0;
        state_ = GimbalState::TRACKING;
        updateTiltLimitsForState();
    }
}

bool GimbalController::gotoAngles(float pan_deg, float tilt_deg) {
    if (state_ == GimbalState::FAULT || !std::isfinite(pan_deg) || !std::isfinite(tilt_deg)) {
        return false;
    }
    pan_enabled_ = true;
    tilt_enabled_ = true;
    pan_pid_.reset();
    tilt_pid_.reset();
    target_pan_deg_ = std::clamp(pan_deg, MechanicalLimits::kPanSoftMinDeg, MechanicalLimits::kPanSoftMaxDeg);
    target_tilt_deg_ = std::clamp(tilt_deg, MechanicalLimits::kTiltTrackMinDeg, MechanicalLimits::kTiltSoftMaxDeg);
    state_ = GimbalState::PRESET_MOVE;
    // Allow smooth exit from -90 deg privacy park back into tracking range
    if (tilt_planner_.position() < MechanicalLimits::kTiltTrackMinDeg) {
        tilt_planner_.setLimits(MechanicalLimits::kTiltHardMinDeg, MechanicalLimits::kTiltSoftMaxDeg);
    } else {
        updateTiltLimitsForState();
    }
    return true;
}

bool GimbalController::recallPreset(uint8_t slot_1_to_3) {
    if (slot_1_to_3 < 1 || slot_1_to_3 > 3 || state_ == GimbalState::FAULT) {
        return false;
    }
    active_preset_ = slot_1_to_3;
    const auto& p = presets_[slot_1_to_3 - 1];
    return gotoAngles(p.pan_deg, p.tilt_deg);
}

bool GimbalController::savePreset(uint8_t slot_1_to_3, float pan_deg, float tilt_deg) {
    if (slot_1_to_3 < 1 || slot_1_to_3 > 3 || !std::isfinite(pan_deg) || !std::isfinite(tilt_deg)) {
        return false;
    }
    presets_[slot_1_to_3 - 1].pan_deg =
        std::clamp(pan_deg, MechanicalLimits::kPanSoftMinDeg, MechanicalLimits::kPanSoftMaxDeg);
    presets_[slot_1_to_3 - 1].tilt_deg =
        std::clamp(tilt_deg, MechanicalLimits::kTiltTrackMinDeg, MechanicalLimits::kTiltSoftMaxDeg);
    return true;
}

const PresetSlot& GimbalController::preset(uint8_t slot_1_to_3) const {
    const uint8_t idx = (slot_1_to_3 >= 1 && slot_1_to_3 <= 3) ? static_cast<uint8_t>(slot_1_to_3 - 1) : 0;
    return presets_[idx];
}

void GimbalController::setPrivacyMode(bool enable) {
    if (state_ == GimbalState::FAULT) {
        return;
    }
    pan_pid_.reset();
    tilt_pid_.reset();
    if (enable) {
        pan_enabled_ = true;
        tilt_enabled_ = true;
        target_pan_deg_ = 0.0f;
        target_tilt_deg_ = MechanicalLimits::kTiltPrivacyParkDeg; // -90 deg facing 05_blackout pad
        active_preset_ = 0;
        state_ = GimbalState::PRIVACY_PARKING;
        updateTiltLimitsForState();
        last_telemetry_.state = state_;
        last_telemetry_.target_pan_deg = target_pan_deg_;
        last_telemetry_.target_tilt_deg = target_tilt_deg_;
        last_telemetry_.rgb = computeRgbForState();
    } else {
        // Wake from privacy mode -> return to Preset 1 (Face Center 0, 0)
        recallPreset(1);
    }
}

void GimbalController::updateHallSensors(bool pan_hall_active, bool tilt_hall_active) {
    hall_pan_ = pan_hall_active;
    hall_tilt_ = tilt_hall_active;
}

void GimbalController::updatePrivacyButton(bool button_pressed) {
    if (button_pressed == raw_btn_prev_) {
        btn_stable_ms_ += static_cast<uint32_t>(MechanicalLimits::kControlDt * 1000.0f);
    } else {
        raw_btn_prev_ = button_pressed;
        btn_stable_ms_ = 0;
    }

    if (btn_stable_ms_ >= kButtonDebounceMs && button_pressed != debounced_btn_) {
        debounced_btn_ = button_pressed;
        if (debounced_btn_) {
            // Rising edge (button pressed)
            if (pending_clicks_ == 0) {
                pending_clicks_ = 1;
                first_click_ms_ = tick_ms_;
            } else if ((tick_ms_ - first_click_ms_) <= kDoubleClickWindowMs) {
                // Double-click detected -> toggle Privacy Bow-Down Mode!
                pending_clicks_ = 0;
                const bool in_privacy =
                    (state_ == GimbalState::PRIVACY_PARKING || state_ == GimbalState::PRIVACY_PARKED);
                setPrivacyMode(!in_privacy);
            }
        }
    }

    // Single-click timeout -> cycle presets 1 -> 2 -> 3 (ignored while parked in privacy)
    if (pending_clicks_ == 1 && (tick_ms_ - first_click_ms_) > kDoubleClickWindowMs) {
        pending_clicks_ = 0;
        if (state_ != GimbalState::PRIVACY_PARKING && state_ != GimbalState::PRIVACY_PARKED &&
            state_ != GimbalState::FAULT) {
            const uint8_t next_slot = static_cast<uint8_t>((active_preset_ % 3) + 1);
            recallPreset(next_slot);
        }
    }
}

RgbColor GimbalController::computeRgbForState() const {
    switch (state_) {
        case GimbalState::HOMING:
            return RgbColor{56, 189, 248};   // Sky cyan homing sweep
        case GimbalState::IDLE:
            return RgbColor{14, 165, 233};   // Calm cyan ready
        case GimbalState::TRACKING:
            return RgbColor{16, 185, 129};   // Emerald active AI tracking
        case GimbalState::PRESET_MOVE:
            return RgbColor{99, 102, 241};   // Indigo cinema preset move
        case GimbalState::PRIVACY_PARKING:
        case GimbalState::PRIVACY_PARKED:
            return RgbColor{234, 122, 54};   // Signature warm copper-amber privacy indicator
        case GimbalState::FAULT:
            return RgbColor{239, 68, 68};    // Red fault alert
    }
    return RgbColor{14, 165, 233};
}

GimbalTelemetry GimbalController::tick(float dt_s) {
    tick_ms_ += static_cast<uint32_t>(std::lround(dt_s * 1000.0f));

    // Unexpected Hall endstop trigger guard during normal operation (anti-collision protection)
    if (state_ != GimbalState::HOMING && state_ != GimbalState::FAULT &&
        state_ != GimbalState::PRIVACY_PARKED) {
        const bool pan_near_end = std::fabs(pan_planner_.position()) > 130.0f;
        const bool tilt_near_end =
            tilt_planner_.position() > 52.0f || tilt_planner_.position() < -85.0f;
        if ((hall_pan_ && pan_near_end) || (hall_tilt_ && tilt_near_end)) {
            pan_enabled_ = false;
            tilt_enabled_ = false;
            pan_pid_.reset();
            tilt_pid_.reset();
            state_ = GimbalState::FAULT;
        }
    }

    switch (state_) {
        case GimbalState::HOMING: {
            // Safe slow seek (-20 deg/s) until Hall-effect zero sensors trigger
            if (!pan_homed_) {
                if (hall_pan_) {
                    pan_planner_.reset(0.0f);
                    pan_homed_ = true;
                } else {
                    pan_planner_.stepToVelocity(-20.0f, dt_s);
                }
            }
            if (!tilt_homed_) {
                if (hall_tilt_) {
                    tilt_planner_.reset(0.0f);
                    tilt_homed_ = true;
                } else {
                    tilt_planner_.stepToVelocity(-15.0f, dt_s);
                }
            }
            if (pan_homed_ && tilt_homed_) {
                target_pan_deg_ = 0.0f;
                target_tilt_deg_ = 0.0f;
                active_preset_ = 1;
                state_ = GimbalState::IDLE;
                updateTiltLimitsForState();
            }
            break;
        }

        case GimbalState::TRACKING: {
            const bool lost = (tick_ms_ - last_track_ms_) > kTrackingLossTimeoutMs || track_conf_ < 0.25f;
            if (lost) {
                // Smoothly decelerate to stop and transition to IDLE
                pan_planner_.stepToVelocity(0.0f, dt_s);
                tilt_planner_.stepToVelocity(0.0f, dt_s);
                if (std::fabs(pan_planner_.velocity()) < 0.5f && std::fabs(tilt_planner_.velocity()) < 0.5f) {
                    pan_pid_.reset();
                    tilt_pid_.reset();
                    state_ = GimbalState::IDLE;
                }
            } else {
                // 200 Hz PID velocity commands shaped by jerk-limited S-curve planner
                // Assume nominal 70 deg horizontal FOV (35 deg half-FOV) & 45 deg vertical FOV (22.5 deg half-FOV)
                const float v_pan = pan_pid_.update(track_err_x_, 35.0f, dt_s);
                const float v_tilt = tilt_pid_.update(track_err_y_, 22.5f, dt_s);
                pan_planner_.stepToVelocity(v_pan, dt_s);
                tilt_planner_.stepToVelocity(v_tilt, dt_s);
            }
            target_pan_deg_ = pan_planner_.position();
            target_tilt_deg_ = tilt_planner_.position();
            break;
        }

        case GimbalState::PRESET_MOVE: {
            pan_planner_.stepToPosition(target_pan_deg_, dt_s);
            tilt_planner_.stepToPosition(target_tilt_deg_, dt_s);
            // Once tilt re-enters tracking zone from privacy park, re-lock normal lower limit
            if (tilt_planner_.position() >= MechanicalLimits::kTiltTrackMinDeg) {
                updateTiltLimitsForState();
            }
            if (pan_planner_.isSettledAt(target_pan_deg_) && tilt_planner_.isSettledAt(target_tilt_deg_)) {
                state_ = GimbalState::IDLE;
            }
            break;
        }

        case GimbalState::PRIVACY_PARKING: {
            pan_planner_.stepToPosition(0.0f, dt_s);
            tilt_planner_.stepToPosition(MechanicalLimits::kTiltPrivacyParkDeg, dt_s);
            if (pan_planner_.isSettledAt(0.0f, 0.15f, 0.8f) &&
                tilt_planner_.isSettledAt(MechanicalLimits::kTiltPrivacyParkDeg, 0.15f, 0.8f)) {
                // Phase 1 safety contract: isolate tilt drive once parked at -90 deg
                tilt_enabled_ = false;
                state_ = GimbalState::PRIVACY_PARKED;
            }
            break;
        }

        case GimbalState::PRIVACY_PARKED: {
            tilt_enabled_ = false;
            pan_planner_.stepToVelocity(0.0f, dt_s);
            break;
        }

        case GimbalState::IDLE: {
            pan_planner_.stepToVelocity(0.0f, dt_s);
            tilt_planner_.stepToVelocity(0.0f, dt_s);
            break;
        }

        case GimbalState::FAULT: {
            pan_enabled_ = false;
            tilt_enabled_ = false;
            break;
        }
    }

    last_telemetry_.tick_ms = tick_ms_;
    last_telemetry_.state = state_;
    last_telemetry_.pan_deg = pan_planner_.position();
    last_telemetry_.tilt_deg = tilt_planner_.position();
    last_telemetry_.pan_vel_deg_s = pan_planner_.velocity();
    last_telemetry_.tilt_vel_deg_s = tilt_planner_.velocity();
    last_telemetry_.pan_accel_deg_s2 = pan_planner_.acceleration();
    last_telemetry_.tilt_accel_deg_s2 = tilt_planner_.acceleration();
    last_telemetry_.target_pan_deg = target_pan_deg_;
    last_telemetry_.target_tilt_deg = target_tilt_deg_;
    last_telemetry_.pan_motor_enabled = pan_enabled_;
    last_telemetry_.tilt_motor_enabled = tilt_enabled_;
    last_telemetry_.hall_pan_triggered = hall_pan_;
    last_telemetry_.hall_tilt_triggered = hall_tilt_;
    last_telemetry_.active_preset = active_preset_;
    last_telemetry_.rgb = computeRgbForState();
    return last_telemetry_;
}

} // namespace trackcam
