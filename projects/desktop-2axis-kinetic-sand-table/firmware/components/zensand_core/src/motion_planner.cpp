#include "zensand/motion_planner.hpp"

#include <algorithm>
#include <cmath>

namespace zensand {

double TrapezoidProfile::velocity_at(double t_s) const {
    if (distance_mm <= 0.0 || total_time_s() <= 0.0) {
        return 0.0;
    }
    if (t_s <= 0.0) {
        return v_start_mm_s;
    }
    if (t_s < t_accel_s) {
        return v_start_mm_s + accel_mm_s2 * t_s;
    }
    if (t_s < t_accel_s + t_cruise_s) {
        return v_peak_mm_s;
    }
    const double t_d = t_s - t_accel_s - t_cruise_s;
    if (t_d < t_decel_s) {
        return std::max(v_end_mm_s, v_peak_mm_s - accel_mm_s2 * t_d);
    }
    return v_end_mm_s;
}

double TrapezoidProfile::position_at(double t_s) const {
    if (distance_mm <= 0.0 || t_s <= 0.0) {
        return 0.0;
    }
    const double t_total = total_time_s();
    if (t_s >= t_total) {
        return distance_mm;
    }
    if (t_s <= t_accel_s) {
        return v_start_mm_s * t_s + 0.5 * accel_mm_s2 * t_s * t_s;
    }
    const double d_accel = v_start_mm_s * t_accel_s + 0.5 * accel_mm_s2 * t_accel_s * t_accel_s;
    if (t_s <= t_accel_s + t_cruise_s) {
        return d_accel + v_peak_mm_s * (t_s - t_accel_s);
    }
    const double d_cruise = v_peak_mm_s * t_cruise_s;
    const double t_d = t_s - t_accel_s - t_cruise_s;
    return std::min(distance_mm, d_accel + d_cruise + v_peak_mm_s * t_d - 0.5 * accel_mm_s2 * t_d * t_d);
}

MotionPlanner::MotionPlanner(const MachineConfig& cfg) : cfg_(cfg), kin_(cfg) {}

TrapezoidProfile MotionPlanner::plan_trapezoid(double distance_mm,
                                               double v_max_mm_s,
                                               double accel_mm_s2,
                                               double v_start_mm_s,
                                               double v_end_mm_s) const {
    TrapezoidProfile prof;
    if (distance_mm <= 1e-9) {
        return prof;
    }

    const double a = std::max(1e-3, accel_mm_s2);
    const double vmax = std::max(1e-3, v_max_mm_s);
    double vs = std::clamp(v_start_mm_s, 0.0, vmax);
    double ve = std::clamp(v_end_mm_s, 0.0, vmax);

    // Ensure ve is physically reachable from vs within distance_mm
    const double max_ve = std::sqrt(vs * vs + 2.0 * a * distance_mm);
    if (ve > max_ve) {
        ve = max_ve;
    }
    const double max_vs = std::sqrt(ve * ve + 2.0 * a * distance_mm);
    if (vs > max_vs) {
        vs = max_vs;
    }

    // Distance required to accelerate vs -> vmax and decelerate vmax -> ve
    const double d_acc_full = std::max(0.0, (vmax * vmax - vs * vs) / (2.0 * a));
    const double d_dec_full = std::max(0.0, (vmax * vmax - ve * ve) / (2.0 * a));

    prof.distance_mm = distance_mm;
    prof.v_start_mm_s = vs;
    prof.v_end_mm_s = ve;
    prof.accel_mm_s2 = a;

    if (d_acc_full + d_dec_full <= distance_mm) {
        prof.v_peak_mm_s = vmax;
        prof.t_accel_s = std::max(0.0, (vmax - vs) / a);
        prof.t_decel_s = std::max(0.0, (vmax - ve) / a);
        prof.t_cruise_s = (distance_mm - d_acc_full - d_dec_full) / vmax;
    } else {
        // Triangular profile
        const double v_peak_sq = 0.5 * (vs * vs + ve * ve + 2.0 * a * distance_mm);
        const double v_peak = std::sqrt(std::max(0.0, v_peak_sq));
        prof.v_peak_mm_s = v_peak;
        prof.t_accel_s = std::max(0.0, (v_peak - vs) / a);
        prof.t_decel_s = std::max(0.0, (v_peak - ve) / a);
        prof.t_cruise_s = 0.0;
    }
    return prof;
}

std::vector<PlannedMove> MotionPlanner::plan_trajectory(const std::vector<ThrPoint>& points,
                                                        const PolarPose& initial_pose,
                                                        double speed_scale) const {
    std::vector<PlannedMove> moves;
    if (points.empty()) {
        return moves;
    }

    const double scale = std::clamp(speed_scale, 0.1, 3.0);
    const double max_v_cart = cfg_.max_linear_speed_mm_s * scale;
    const double max_a_cart = cfg_.max_linear_accel_mm_s2 * scale;
    const double max_step_hz = cfg_.max_step_rate_hz * scale;

    // 1. Expand all waypoints into micro-segments obeying chord tolerance & anti-windup
    std::vector<PolarPose> waypoints;
    waypoints.push_back(initial_pose);
    PolarPose cur = initial_pose;
    for (const auto& pt : points) {
        PolarPose target = kin_.thr_to_pose(pt);
        target.theta_rad = kin_.apply_anti_windup(cur.theta_rad, target.theta_rad, target.rho_mm);
        const auto subs = kin_.subdivide_segment(cur, target);
        for (const auto& s : subs) {
            waypoints.push_back(s);
        }
        cur = target;
    }

    if (waypoints.size() < 2) {
        return moves;
    }

    const size_t n_seg = waypoints.size() - 1;
    std::vector<double> seg_dist(n_seg, 0.0);
    std::vector<double> seg_vmax(n_seg, max_v_cart);
    std::vector<MotorSteps> wp_steps(waypoints.size());
    for (size_t i = 0; i < waypoints.size(); ++i) {
        wp_steps[i] = kin_.pose_to_steps(waypoints[i]);
    }

    for (size_t i = 0; i < n_seg; ++i) {
        const auto xy0 = PolarKinematics::polar_to_cartesian(waypoints[i]);
        const auto xy1 = PolarKinematics::polar_to_cartesian(waypoints[i + 1]);
        double d = std::hypot(xy1.first - xy0.first, xy1.second - xy0.second);

        const int64_t d_th_steps = std::llabs(wp_steps[i + 1].theta_steps - wp_steps[i].theta_steps);
        const int64_t d_rh_steps = std::llabs(wp_steps[i + 1].rho_steps - wp_steps[i].rho_steps);
        const int64_t max_axis_steps = std::max(d_th_steps, d_rh_steps);

        if (max_axis_steps == 0) {
            seg_dist[i] = 0.0;
            continue;
        }
        // Handle pure rotation at rho == 0 where Cartesian distance is 0 but theta steps > 0
        if (d < 1e-6) {
            d = static_cast<double>(max_axis_steps) / std::max(1.0, cfg_.rho_steps_per_mm());
        }
        seg_dist[i] = d;

        // Enforce stepper motor pull-in/slew frequency limit on both axes
        const double min_seg_time = static_cast<double>(max_axis_steps) / max_step_hz;
        const double step_limited_v = d / std::max(1e-6, min_seg_time);
        seg_vmax[i] = std::min(max_v_cart, step_limited_v);
    }

    // 2. Junction velocity blending (cosine cornering + forward/backward lookahead pass)
    std::vector<double> junction_v(waypoints.size(), 0.0);
    for (size_t i = 1; i < n_seg; ++i) {
        if (seg_dist[i - 1] <= 1e-9 || seg_dist[i] <= 1e-9) {
            junction_v[i] = 0.0;
            continue;
        }
        const auto p0 = PolarKinematics::polar_to_cartesian(waypoints[i - 1]);
        const auto p1 = PolarKinematics::polar_to_cartesian(waypoints[i]);
        const auto p2 = PolarKinematics::polar_to_cartesian(waypoints[i + 1]);
        const double v1x = p1.first - p0.first;
        const double v1y = p1.second - p0.second;
        const double v2x = p2.first - p1.first;
        const double v2y = p2.second - p1.second;
        const double l1 = std::hypot(v1x, v1y);
        const double l2 = std::hypot(v2x, v2y);
        if (l1 < 1e-6 || l2 < 1e-6) {
            junction_v[i] = 0.0;
            continue;
        }
        const double cos_ang = std::clamp((v1x * v2x + v1y * v2y) / (l1 * l2), -1.0, 1.0);
        // Smooth blend factor: 1.0 for straight line, 0.0 for >= 90 deg corner
        const double corner_factor = std::max(0.0, cos_ang);
        junction_v[i] = std::min(seg_vmax[i - 1], seg_vmax[i]) * corner_factor;
    }

    // Forward pass
    for (size_t i = 0; i < n_seg; ++i) {
        const double max_next = std::sqrt(junction_v[i] * junction_v[i] + 2.0 * max_a_cart * seg_dist[i]);
        junction_v[i + 1] = std::min(junction_v[i + 1], max_next);
    }
    // Backward pass
    for (size_t i = n_seg; i-- > 0;) {
        const double max_prev = std::sqrt(junction_v[i + 1] * junction_v[i + 1] + 2.0 * max_a_cart * seg_dist[i]);
        junction_v[i] = std::min(junction_v[i], max_prev);
    }

    // 3. Emit PlannedMove entries
    moves.reserve(n_seg);
    for (size_t i = 0; i < n_seg; ++i) {
        if (seg_dist[i] <= 1e-9) {
            continue;
        }
        PlannedMove m;
        m.from = waypoints[i];
        m.to = waypoints[i + 1];
        m.start_steps = wp_steps[i];
        m.end_steps = wp_steps[i + 1];
        m.profile = plan_trapezoid(seg_dist[i], seg_vmax[i], max_a_cart, junction_v[i], junction_v[i + 1]);
        moves.push_back(m);
    }
    return moves;
}

std::vector<StepEvent> MotionPlanner::generate_step_events(const PlannedMove& move,
                                                           uint64_t start_time_us) const {
    const int64_t d_th = move.end_steps.theta_steps - move.start_steps.theta_steps;
    const int64_t d_rh = move.end_steps.rho_steps - move.start_steps.rho_steps;
    const int64_t n_th = std::llabs(d_th);
    const int64_t n_rh = std::llabs(d_rh);
    const int64_t n_major = std::max(n_th, n_rh);
    if (n_major == 0) {
        return {};
    }

    const int8_t th_dir = (d_th > 0) ? 1 : ((d_th < 0) ? -1 : 0);
    const int8_t rh_dir = (d_rh > 0) ? 1 : ((d_rh < 0) ? -1 : 0);

    // Invert position_at(t) via binary search so every step lands at the exact trapezoidal instant
    const double total_t = move.profile.total_time_s();
    const double total_d = move.profile.distance_mm;

    auto time_for_fraction = [&](double frac) -> double {
        const double target_d = frac * total_d;
        double lo = 0.0;
        double hi = total_t;
        for (int iter = 0; iter < 28; ++iter) {
            const double mid = 0.5 * (lo + hi);
            if (move.profile.position_at(mid) < target_d) {
                lo = mid;
            } else {
                hi = mid;
            }
        }
        return 0.5 * (lo + hi);
    };

    std::vector<StepEvent> events;
    events.reserve(static_cast<size_t>(n_major));

    int64_t th_emitted = 0;
    int64_t rh_emitted = 0;
    uint64_t last_ts = start_time_us;

    for (int64_t i = 1; i <= n_major; ++i) {
        const double frac = (static_cast<double>(i) - 0.5) / static_cast<double>(n_major);
        const double t_s = time_for_fraction(frac);
        uint64_t ts = start_time_us + static_cast<uint64_t>(std::llround(t_s * 1e6));
        if (ts < last_ts) {
            ts = last_ts;
        }
        last_ts = ts;

        StepEvent ev{};
        ev.timestamp_us = ts;

        // Bresenham/DDA synchronization guaranteeing exact total steps for both axes
        const int64_t target_th = (n_th * i + n_major / 2) / n_major;
        const int64_t target_rh = (n_rh * i + n_major / 2) / n_major;
        if (target_th > th_emitted) {
            ev.theta_dir = th_dir;
            ++th_emitted;
        }
        if (target_rh > rh_emitted) {
            ev.rho_dir = rh_dir;
            ++rh_emitted;
        }
        events.push_back(ev);
    }

    return events;
}

}  // namespace zensand
