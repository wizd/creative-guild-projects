#pragma once

#include <utility>
#include <vector>

#include "zensand/config.hpp"

namespace zensand {

/**
 * Polar kinematics, dual-motor anti-windup / coupling compensation,
 * and Cartesian chord-error subdivision for ZenSand Mini.
 */
class PolarKinematics {
public:
    explicit PolarKinematics(const MachineConfig& cfg = MachineConfig{});

    const MachineConfig& config() const { return cfg_; }

    // Convert normalized .thr point to physical polar pose (clamped to [rho_min_mm, rho_max_mm]).
    PolarPose thr_to_pose(const ThrPoint& pt) const;

    // Convert physical polar pose to Cartesian (x, y) in mm.
    static std::pair<double, double> polar_to_cartesian(const PolarPose& pose);

    // Inverse kinematics: physical polar pose -> motor step counts with optional coupling compensation.
    MotorSteps pose_to_steps(const PolarPose& pose) const;

    // Forward kinematics: motor step counts -> physical polar pose.
    PolarPose steps_to_pose(const MotorSteps& steps) const;

    // Anti-windup angle conditioning:
    //  - In continuous slip-ring mode: preserves exact unwrapped delta theta.
    //  - In bounded anti-windup mode: smoothly unwraps or rewinds theta to stay within
    //    [-max_theta_turns * 2pi, +max_theta_turns * 2pi] via shortest safe turn when near center.
    double apply_anti_windup(double current_theta_rad, double target_theta_rad, double rho_mm) const;

    // Subdivide a polar move (a -> b) so Cartesian chord deviation <= cfg_.max_chord_error_mm
    // and angular delta per micro-segment <= cfg_.max_theta_step_rad.
    std::vector<PolarPose> subdivide_segment(const PolarPose& a, const PolarPose& b) const;

    // Compute exact Cartesian arc length approximation along polar segment (a -> b) in mm.
    double segment_length_mm(const PolarPose& a, const PolarPose& b) const;

private:
    MachineConfig cfg_;
};

}  // namespace zensand
