#include "zensand/kinematics.hpp"

#include <algorithm>
#include <cmath>

namespace zensand {

PolarKinematics::PolarKinematics(const MachineConfig& cfg) : cfg_(cfg) {}

PolarPose PolarKinematics::thr_to_pose(const ThrPoint& pt) const {
    const double rho_clamped = std::clamp(pt.rho_norm, 0.0, 1.0);
    const double rho_mm = cfg_.rho_min_mm + rho_clamped * (cfg_.rho_max_mm - cfg_.rho_min_mm);
    return PolarPose{pt.theta_rad, rho_mm};
}

std::pair<double, double> PolarKinematics::polar_to_cartesian(const PolarPose& pose) {
    return {pose.rho_mm * std::cos(pose.theta_rad), pose.rho_mm * std::sin(pose.theta_rad)};
}

MotorSteps PolarKinematics::pose_to_steps(const PolarPose& pose) const {
    const double rho_safe = std::clamp(pose.rho_mm, cfg_.rho_min_mm, cfg_.rho_max_mm);
    const double theta_steps_f = pose.theta_rad * cfg_.theta_steps_per_rad();
    // Coupling compensation: subtract parasitic rho advance induced by theta rotation
    const double compensated_rho_mm = rho_safe - (pose.theta_rad * cfg_.rho_per_theta_rad_mm);
    const double rho_steps_f = compensated_rho_mm * cfg_.rho_steps_per_mm();
    return MotorSteps{
        static_cast<int64_t>(std::llround(theta_steps_f)),
        static_cast<int64_t>(std::llround(rho_steps_f)),
    };
}

PolarPose PolarKinematics::steps_to_pose(const MotorSteps& steps) const {
    const double theta_rad = static_cast<double>(steps.theta_steps) / cfg_.theta_steps_per_rad();
    const double raw_rho_mm = static_cast<double>(steps.rho_steps) / cfg_.rho_steps_per_mm();
    const double rho_mm = raw_rho_mm + (theta_rad * cfg_.rho_per_theta_rad_mm);
    return PolarPose{theta_rad, rho_mm};
}

double PolarKinematics::apply_anti_windup(double current_theta_rad,
                                          double target_theta_rad,
                                          double rho_mm) const {
    if (!cfg_.enable_anti_windup) {
        return target_theta_rad;
    }

    const double max_abs_theta = std::max(1.0, cfg_.max_theta_turns) * kTwoPi;
    double candidate = target_theta_rad;

    // When the ball is very near the table center (rho <= 1.5 mm), angular orientation
    // is visually degenerate, so we can safely unwind full revolutions to stay within bounds.
    if (rho_mm <= 1.5) {
        double wrapped = std::fmod(candidate, kTwoPi);
        if (wrapped > kPi) {
            wrapped -= kTwoPi;
        } else if (wrapped < -kPi) {
            wrapped += kTwoPi;
        }
        return wrapped;
    }

    // Shift by integer multiples of 2*pi if exceeding cable/windup envelope
    while (candidate > max_abs_theta) {
        candidate -= kTwoPi;
    }
    while (candidate < -max_abs_theta) {
        candidate += kTwoPi;
    }

    // Choose equivalent angle closest to current_theta_rad inside [-max_abs_theta, +max_abs_theta]
    const double delta = candidate - current_theta_rad;
    if (delta > kPi && (candidate - kTwoPi) >= -max_abs_theta) {
        candidate -= kTwoPi;
    } else if (delta < -kPi && (candidate + kTwoPi) <= max_abs_theta) {
        candidate += kTwoPi;
    }
    return candidate;
}

std::vector<PolarPose> PolarKinematics::subdivide_segment(const PolarPose& a, const PolarPose& b) const {
    const double d_theta = b.theta_rad - a.theta_rad;
    const double d_rho = b.rho_mm - a.rho_mm;
    const double r_max = std::max(std::abs(a.rho_mm), std::abs(b.rho_mm));

    // Angular subdivision needed to bound Cartesian sagitta / chord error:
    // sagitta s = r * (1 - cos(dphi / 2)) <= max_chord_error_mm
    int n_chord = 1;
    if (r_max > 1e-6 && std::abs(d_theta) > 1e-6 && cfg_.max_chord_error_mm > 1e-6) {
        const double ratio = std::clamp(1.0 - cfg_.max_chord_error_mm / r_max, -1.0, 1.0);
        const double max_dphi = std::max(1e-3, 2.0 * std::acos(ratio));
        n_chord = std::max(1, static_cast<int>(std::ceil(std::abs(d_theta) / max_dphi)));
    }

    int n_angle = 1;
    if (cfg_.max_theta_step_rad > 1e-6) {
        n_angle = std::max(1, static_cast<int>(std::ceil(std::abs(d_theta) / cfg_.max_theta_step_rad)));
    }

    // Also limit linear span per micro-segment to 2.0 mm for smooth velocity blending
    const double approx_len = std::hypot(d_rho, 0.5 * (a.rho_mm + b.rho_mm) * d_theta);
    const int n_len = std::max(1, static_cast<int>(std::ceil(approx_len / 2.0)));

    const int steps = std::min(5000, std::max({n_chord, n_angle, n_len}));

    std::vector<PolarPose> out;
    out.reserve(static_cast<size_t>(steps));
    for (int i = 1; i <= steps; ++i) {
        const double u = static_cast<double>(i) / static_cast<double>(steps);
        PolarPose p{
            a.theta_rad + d_theta * u,
            std::clamp(a.rho_mm + d_rho * u, cfg_.rho_min_mm, cfg_.rho_max_mm),
        };
        out.push_back(p);
    }
    return out;
}

double PolarKinematics::segment_length_mm(const PolarPose& a, const PolarPose& b) const {
    const auto sub = subdivide_segment(a, b);
    double total = 0.0;
    auto prev_xy = polar_to_cartesian(a);
    for (const auto& pose : sub) {
        const auto cur_xy = polar_to_cartesian(pose);
        total += std::hypot(cur_xy.first - prev_xy.first, cur_xy.second - prev_xy.second);
        prev_xy = cur_xy;
    }
    return total;
}

}  // namespace zensand
