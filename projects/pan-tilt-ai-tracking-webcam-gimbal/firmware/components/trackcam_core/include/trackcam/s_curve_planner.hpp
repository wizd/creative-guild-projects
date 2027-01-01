#pragma once

#include "trackcam/config.hpp"

namespace trackcam {

/**
 * 200 Hz Jerk-Limited S-Curve Single-Axis Motion Planner.
 * Guarantees C^2 smooth velocity/acceleration transitions (zero jitter cinema moves)
 * and strict adherence to position soft/hard limits without overshoot.
 */
class SCurvePlanner {
public:
    SCurvePlanner(float min_deg, float max_deg, const MotionProfileParams& profile = MotionProfileParams{});

    void setLimits(float min_deg, float max_deg);
    void setProfile(const MotionProfileParams& profile);
    void reset(float pos_deg);

    /**
     * Position-tracking step toward target_deg (used for presets, GOTO, and privacy park).
     * Enforces max_vel, max_accel, max_jerk and stops smoothly at [min_deg, max_deg].
     */
    float stepToPosition(float target_deg, float dt_s = MechanicalLimits::kControlDt);

    /**
     * Velocity-tracking step toward desired_vel_deg_s (used for live 200 Hz PID face tracking).
     * Applies jerk/accel shaping AND predictive braking before [min_deg, max_deg] limits.
     */
    float stepToVelocity(float desired_vel_deg_s, float dt_s = MechanicalLimits::kControlDt);

    /**
     * Compute minimum smooth stopping distance from current (vel_, accel_) respecting max_accel & max_jerk.
     */
    float computeStoppingDistance(float vel, float accel) const;

    float position() const { return pos_; }
    float velocity() const { return vel_; }
    float acceleration() const { return accel_; }
    float minLimit() const { return min_deg_; }
    float maxLimit() const { return max_deg_; }

    bool isSettledAt(float target_deg, float pos_tol_deg = 0.08f, float vel_tol_deg_s = 0.5f) const;

private:
    float min_deg_;
    float max_deg_;
    MotionProfileParams profile_;
    float pos_ = 0.0f;
    float vel_ = 0.0f;
    float accel_ = 0.0f;

    void applyAcceleration(float target_accel, float dt_s);
};

} // namespace trackcam
