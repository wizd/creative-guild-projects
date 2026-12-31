#pragma once

#include <cmath>
#include <cstdint>

namespace zensand {

constexpr double kPi = 3.14159265358979323846;
constexpr double kTwoPi = 2.0 * kPi;

/**
 * Physical and kinematic parameters locked to Phase 1 MECHANICAL_INTERFACE.json (rev 1.0-prototype).
 */
struct MachineConfig {
    // Geometry (mm)
    double field_diameter_mm = 205.0;
    double ball_diameter_mm = 10.0;
    double rho_min_mm = 0.0;
    double rho_max_mm = 88.0;

    // Theta axis: 28BYJ-48 5V -> 20T pinion driving 172T rotor gear (motor turns = -8.6 * table turns)
    double theta_gear_ratio = -172.0 / 20.0;  // -8.6
    double theta_motor_steps_per_rev = 4096.0; // 28BYJ-48 8-step half-step (or 4075.7728 empirical)

    // Rho axis: 28BYJ-48 5V -> 24T pinion (pitch diameter 24 mm -> 75.398223686 mm/turn)
    double rho_pinion_pitch_d_mm = 24.0;
    double rho_motor_steps_per_rev = 4096.0;

    // Anti-windup & mechanical coupling compensation
    // Phase 1 mounts rho motor on the rotor via an 8-ch slip ring (coupling_ratio = 0.0, continuous theta).
    // For coaxial/fixed-base retrofits or slip-ring cable strain limits:
    //   - rho_per_theta_rad_mm compensates parasitic rho advance per radian of theta rotation.
    //   - enable_anti_windup wraps theta to stay within [-max_theta_turns*2pi, +max_theta_turns*2pi].
    double rho_per_theta_rad_mm = 0.0;
    bool enable_anti_windup = false;
    double max_theta_turns = 20.0;

    // Motion safety limits (28BYJ-48 torque & N52 magnetic coupling envelope)
    double max_linear_speed_mm_s = 6.5;       // Conservative default for 28BYJ-48 + 10mm steel ball
    double max_linear_accel_mm_s2 = 15.0;
    double max_step_rate_hz = 450.0;          // 28BYJ-48 safe pull-in/slew half-step frequency
    double max_chord_error_mm = 0.50;         // Polar-to-Cartesian interpolation chord tolerance
    double max_theta_step_rad = 0.05;         // Max angular step per subdivided segment

    // Homing safety parameters (Phase 1 rho rack has NO mechanical end-stop!)
    double home_fast_speed_mm_s = 4.0;
    double home_slow_speed_mm_s = 1.5;
    double home_theta_fast_rad_s = 0.072;     // ~404 steps/s (<450 Hz limit), full 2*pi rev in ~87 s
    double home_theta_slow_rad_s = 0.025;
    double home_backoff_mm = 6.0;
    double home_backoff_rad = 0.20;
    double home_rho_timeout_s = 30.0;         // Max travel 88 mm at 4 mm/s = 22 s -> 30 s hard cutoff
    double home_theta_timeout_s = 110.0;      // Full 360 deg turn (~87 s) + safety margin
    uint8_t hall_debounce_samples = 4;        // Reject spurious main-magnet / electrical noise
    double theta_home_offset_rad = kPi;       // Phase 1 theta Hall sits at X=-70 mm (angle = pi)
    double rho_home_offset_mm = 0.0;          // Phase 1 rho Hall triggers at rho = 0 mm

    double theta_steps_per_rad() const {
        return (theta_motor_steps_per_rev * theta_gear_ratio) / kTwoPi;
    }

    double rho_mm_per_motor_rev() const {
        return kPi * rho_pinion_pitch_d_mm;
    }

    double rho_steps_per_mm() const {
        return rho_motor_steps_per_rev / rho_mm_per_motor_rev();
    }
};

struct ThrPoint {
    double theta_rad = 0.0;
    double rho_norm = 0.0;  // Normalized radius in [0.0, 1.0]
};

struct PolarPose {
    double theta_rad = 0.0;
    double rho_mm = 0.0;
};

struct MotorSteps {
    int64_t theta_steps = 0;
    int64_t rho_steps = 0;
};

}  // namespace zensand
