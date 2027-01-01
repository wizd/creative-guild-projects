#include "trackcam/s_curve_planner.hpp"
#include <algorithm>
#include <cmath>

namespace trackcam {

SCurvePlanner::SCurvePlanner(float min_deg, float max_deg, const MotionProfileParams& profile)
    : min_deg_(min_deg), max_deg_(max_deg), profile_(profile) {}

void SCurvePlanner::setLimits(float min_deg, float max_deg) {
    min_deg_ = std::min(min_deg, max_deg);
    max_deg_ = std::max(min_deg, max_deg);
}

void SCurvePlanner::setProfile(const MotionProfileParams& profile) {
    profile_.max_vel_deg_s = std::clamp(profile.max_vel_deg_s, 5.0f, 360.0f);
    profile_.max_accel_deg_s2 = std::clamp(profile.max_accel_deg_s2, 10.0f, 1500.0f);
    profile_.max_jerk_deg_s3 = std::clamp(profile.max_jerk_deg_s3, 50.0f, 10000.0f);
}

void SCurvePlanner::reset(float pos_deg) {
    pos_ = std::clamp(pos_deg, min_deg_, max_deg_);
    vel_ = 0.0f;
    accel_ = 0.0f;
}

float SCurvePlanner::computeStoppingDistance(float vel, float accel) const {
    const float a_max = profile_.max_accel_deg_s2;
    const float j_max = profile_.max_jerk_deg_s3;
    const float v_abs = std::fabs(vel);
    if (v_abs < 1e-4f && std::fabs(accel) < 1e-4f) {
        return 0.0f;
    }

    // Distance traveled while ramping current co-directional acceleration down to zero
    float d_a0 = 0.0f;
    float v_after_a0 = v_abs;
    if ((vel >= 0.0f && accel > 0.0f) || (vel <= 0.0f && accel < 0.0f)) {
        const float a_abs = std::fabs(accel);
        const float t0 = a_abs / j_max;
        v_after_a0 = v_abs + 0.5f * a_abs * t0;
        d_a0 = v_abs * t0 + (1.0f / 3.0f) * a_abs * t0 * t0;
    }

    // Minimum distance to bring v_after_a0 to 0 with jerk-limited S-curve deceleration
    const float v_crit = (a_max * a_max) / j_max;
    float t_dec = 0.0f;
    if (v_after_a0 <= v_crit) {
        t_dec = 2.0f * std::sqrt(v_after_a0 / j_max);
    } else {
        t_dec = (v_after_a0 / a_max) + (a_max / j_max);
    }
    const float d_dec = 0.5f * v_after_a0 * t_dec;
    return d_a0 + d_dec;
}

void SCurvePlanner::applyAcceleration(float target_accel, float dt_s) {
    const float a_max = profile_.max_accel_deg_s2;
    const float j_max = profile_.max_jerk_deg_s3;
    const float v_max = profile_.max_vel_deg_s;

    const float clamped_target_a = std::clamp(target_accel, -a_max, a_max);
    const float max_da = j_max * dt_s;
    const float da = std::clamp(clamped_target_a - accel_, -max_da, max_da);
    const float prev_a = accel_;
    accel_ = std::clamp(accel_ + da, -a_max, a_max);

    // Trapezoidal velocity & position integration for C^2 continuity
    const float prev_v = vel_;
    vel_ = std::clamp(vel_ + 0.5f * (prev_a + accel_) * dt_s, -v_max, v_max);
    pos_ += 0.5f * (prev_v + vel_) * dt_s;

    // Hard boundary safety clamp (never breach soft/hard limits)
    if (pos_ <= min_deg_) {
        pos_ = min_deg_;
        if (vel_ < 0.0f) vel_ = 0.0f;
        if (accel_ < 0.0f) accel_ = 0.0f;
    } else if (pos_ >= max_deg_) {
        pos_ = max_deg_;
        if (vel_ > 0.0f) vel_ = 0.0f;
        if (accel_ > 0.0f) accel_ = 0.0f;
    }
}

float SCurvePlanner::stepToPosition(float target_deg, float dt_s) {
    if (dt_s <= 0.0f || !std::isfinite(target_deg)) {
        return pos_;
    }

    const float goal = std::clamp(target_deg, min_deg_, max_deg_);
    const float err = goal - pos_;
    const float a_max = profile_.max_accel_deg_s2;
    const float j_max = profile_.max_jerk_deg_s3;
    const float v_max = profile_.max_vel_deg_s;

    // Snap cleanly when already within sub-step deadband
    if (std::fabs(err) < 0.01f && std::fabs(vel_) < 0.25f && std::fabs(accel_) < 2.0f) {
        pos_ = goal;
        vel_ = 0.0f;
        accel_ = 0.0f;
        return pos_;
    }

    // Exact lookahead to zero-acceleration state (eliminates overshoot from finite jerk ramp)
    const float t0 = std::fabs(accel_) / j_max;
    const float vel_pred = vel_ + 0.5f * accel_ * t0;
    const float pos_pred = pos_ + vel_ * t0 + (1.0f / 3.0f) * accel_ * t0 * t0;
    const float err_pred = goal - pos_pred;

    // Exact analytical jerk-limited S-curve velocity envelope v(d) + critically-damped linear cap
    const float dir = (err_pred >= 0.0f) ? 1.0f : -1.0f;
    const float dist = std::fabs(err_pred);
    const float a_e = 0.70f * a_max;
    const float j_e = 0.70f * j_max;
    const float d_crit = (a_e * a_e * a_e) / (j_e * j_e);

    float v_sc = 0.0f;
    if (dist <= d_crit) {
        v_sc = std::cbrt(dist * dist * j_e);
    } else {
        const float b = (a_e * a_e) / j_e;
        v_sc = 0.5f * (-b + std::sqrt(b * b + 8.0f * a_e * dist));
    }
    const float v_lin = 4.5f * dist;
    const float desired_vel = dir * std::min({v_max, v_lin, v_sc});

    // Smooth critically-damped velocity tracking acceleration using predicted velocity
    const float v_err = desired_vel - vel_pred;
    const float desired_a = std::clamp(16.0f * v_err, -a_max, a_max);

    applyAcceleration(desired_a, dt_s);
    return pos_;
}

float SCurvePlanner::stepToVelocity(float desired_vel_deg_s, float dt_s) {
    if (dt_s <= 0.0f || !std::isfinite(desired_vel_deg_s)) {
        return pos_;
    }

    const float v_max = profile_.max_vel_deg_s;
    const float a_max = profile_.max_accel_deg_s2;
    const float j_max = profile_.max_jerk_deg_s3;

    float v_cmd = std::clamp(desired_vel_deg_s, -v_max, v_max);

    // Predictive anti-collision limit guard: enforce smooth braking before [min_deg_, max_deg_]
    const float dist_to_max = std::max(0.0f, max_deg_ - pos_);
    const float dist_to_min = std::max(0.0f, pos_ - min_deg_);
    const float stop_dist = computeStoppingDistance(vel_, accel_);

    if (v_cmd > 0.0f) {
        const float max_safe_v = std::sqrt(2.0f * (0.70f * a_max) * dist_to_max);
        v_cmd = std::min(v_cmd, max_safe_v);
        if (vel_ > 0.0f && stop_dist >= dist_to_max * 0.95f) {
            v_cmd = 0.0f;
        }
    } else if (v_cmd < 0.0f) {
        const float max_safe_v = std::sqrt(2.0f * (0.70f * a_max) * dist_to_min);
        v_cmd = std::max(v_cmd, -max_safe_v);
        if (vel_ < 0.0f && stop_dist >= dist_to_min * 0.95f) {
            v_cmd = 0.0f;
        }
    }

    const float v_err = v_cmd - vel_;
    const float a_cap = std::sqrt(2.0f * j_max * std::fabs(v_err));
    float desired_a = std::clamp(v_err / 0.025f, -a_max, a_max);
    desired_a = std::clamp(desired_a, -a_cap, a_cap);

    applyAcceleration(desired_a, dt_s);
    return pos_;
}

bool SCurvePlanner::isSettledAt(float target_deg, float pos_tol_deg, float vel_tol_deg_s) const {
    return std::fabs(pos_ - target_deg) <= pos_tol_deg && std::fabs(vel_) <= vel_tol_deg_s;
}

} // namespace trackcam
