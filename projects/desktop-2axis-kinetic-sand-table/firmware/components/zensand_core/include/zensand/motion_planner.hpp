#pragma once

#include <cstdint>
#include <vector>

#include "zensand/config.hpp"
#include "zensand/kinematics.hpp"

namespace zensand {

struct TrapezoidProfile {
    double distance_mm = 0.0;
    double v_start_mm_s = 0.0;
    double v_peak_mm_s = 0.0;
    double v_end_mm_s = 0.0;
    double accel_mm_s2 = 0.0;
    double t_accel_s = 0.0;
    double t_cruise_s = 0.0;
    double t_decel_s = 0.0;

    double total_time_s() const { return t_accel_s + t_cruise_s + t_decel_s; }
    double velocity_at(double t_s) const;
    double position_at(double t_s) const;
};

struct StepEvent {
    uint64_t timestamp_us = 0;
    int8_t theta_dir = 0;  // -1, 0, +1
    int8_t rho_dir = 0;    // -1, 0, +1
};

struct PlannedMove {
    PolarPose from;
    PolarPose to;
    MotorSteps start_steps;
    MotorSteps end_steps;
    TrapezoidProfile profile;
};

/**
 * Smooth trapezoidal acceleration/deceleration planner and synchronized
 * dual-axis DDA step event generator.
 */
class MotionPlanner {
public:
    explicit MotionPlanner(const MachineConfig& cfg = MachineConfig{});

    // Compute a smooth trapezoidal or triangular speed profile respecting both linear
    // speed/accel caps and per-axis stepper frequency caps.
    TrapezoidProfile plan_trapezoid(double distance_mm,
                                    double v_max_mm_s,
                                    double accel_mm_s2,
                                    double v_start_mm_s = 0.0,
                                    double v_end_mm_s = 0.0) const;

    // Plan a full sequence of subdivided moves from a .thr trajectory with junction velocity blending.
    std::vector<PlannedMove> plan_trajectory(const std::vector<ThrPoint>& points,
                                             const PolarPose& initial_pose = PolarPose{},
                                             double speed_scale = 1.0) const;

    // Rasterize a single PlannedMove into synchronized microsecond-stamped step pulses.
    std::vector<StepEvent> generate_step_events(const PlannedMove& move,
                                                uint64_t start_time_us = 0) const;

private:
    MachineConfig cfg_;
    PolarKinematics kin_;
};

}  // namespace zensand
