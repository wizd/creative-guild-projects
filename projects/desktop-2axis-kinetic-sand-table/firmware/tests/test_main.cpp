#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <set>
#include <sstream>
#include <string>
#include <vector>

#include "zensand/config.hpp"
#include "zensand/homing.hpp"
#include "zensand/kinematics.hpp"
#include "zensand/motion_planner.hpp"
#include "zensand/patterns.hpp"
#include "zensand/thr_parser.hpp"

namespace {

int g_passed = 0;
int g_failed = 0;

#define CHECK(cond, msg)                                                                  \
    do {                                                                                  \
        if (!(cond)) {                                                                    \
            std::cerr << "[FAIL] " << __func__ << ":" << __LINE__ << " -> " << msg << "\n"; \
            ++g_failed;                                                                   \
            return;                                                                       \
        }                                                                                 \
    } while (0)

#define CHECK_NEAR(actual, expected, tol, msg)                                            \
    do {                                                                                  \
        if (std::abs((actual) - (expected)) > (tol)) {                                    \
            std::cerr << "[FAIL] " << __func__ << ":" << __LINE__ << " -> " << msg        \
                      << " (actual=" << (actual) << ", expected=" << (expected) << ")\n"; \
            ++g_failed;                                                                   \
            return;                                                                       \
        }                                                                                 \
    } while (0)

void test_thr_parser_valid_and_comments() {
    const std::string sample =
        "# Header comment\n"
        "\n"
        "0.0 0.0\n"
        "1.5707963 0.5  # inline comment\n"
        "-3.1415926 1.0\n"
        "6.2831853 1.25  # clamped to 1.0 in clamp mode\n";

    auto res = zensand::ThrParser::parse_string(sample);
    CHECK(res.ok, "Expected valid .thr parse");
    CHECK(res.points.size() == 4, "Expected 4 points");
    CHECK(res.stats.comment_lines == 1, "Expected 1 comment line");
    CHECK(res.stats.empty_lines == 1, "Expected 1 empty line");
    CHECK_NEAR(res.points[1].theta_rad, 1.5707963, 1e-6, "theta[1]");
    CHECK_NEAR(res.points[1].rho_norm, 0.5, 1e-6, "rho[1]");
    CHECK_NEAR(res.points[3].rho_norm, 1.0, 1e-6, "rho clamped to 1.0");
    CHECK(res.stats.total_cartesian_length_mm > 50.0, "Positive path length");

    // Reject mode must fail on rho=1.25
    auto strict = zensand::ThrParser::parse_string(sample, zensand::MachineConfig{},
                                                   zensand::RhoOutOfRangePolicy::kReject);
    CHECK(!strict.ok, "Strict mode should reject rho > 1.0");
    CHECK(strict.errors.size() == 1, "Expected exactly 1 error");
    ++g_passed;
}

void test_thr_parser_malformed_lines() {
    const std::string bad =
        "0.0 0.2\n"
        "not_a_number 0.5\n"
        "1.0\n"
        "1.0 0.5 extra_col\n"
        "2.0 NaN\n";
    auto res = zensand::ThrParser::parse_string(bad);
    CHECK(!res.ok, "Malformed file must fail");
    CHECK(res.points.size() == 1, "Only 1 valid point should be accepted");
    CHECK(res.errors.size() == 4, "Expected 4 parse errors");
    ++g_passed;
}

void test_phase1_kinematics_ratios() {
    zensand::MachineConfig cfg;
    zensand::PolarKinematics kin(cfg);

    // Phase 1 MECHANICAL_INTERFACE.json:
    //   theta: 20T:172T -> motor_output_turns_per_table_turn = -8.6
    //   rho:   24T pinion -> advance_mm_per_turn = 75.398223686 mm
    CHECK_NEAR(cfg.rho_mm_per_motor_rev(), 75.398223686, 1e-6, "rho advance per motor turn");

    // Full 1 revolution of table at rho = 0
    auto s_turn = kin.pose_to_steps({zensand::kTwoPi, 0.0});
    CHECK_NEAR(static_cast<double>(s_turn.theta_steps), -8.6 * 4096.0, 1.0, "1 table rev theta steps");
    CHECK(s_turn.rho_steps == 0, "rho=0 steps");

    // Advance rho by exactly 1 motor turn (75.398223686 mm <= 88 mm)
    auto s_rho = kin.pose_to_steps({0.0, 75.398223686});
    CHECK(s_rho.rho_steps == 4096, "1 rho motor rev = 4096 steps");

    // Soft-limit clamping at 88.0 mm
    auto s_over = kin.pose_to_steps({0.0, 120.0});
    auto s_max = kin.pose_to_steps({0.0, 88.0});
    CHECK(s_over.rho_steps == s_max.rho_steps, "rho soft limit clamp at 88mm");

    // Forward/inverse roundtrip precision
    zensand::PolarPose p{1.2345, 52.75};
    auto back = kin.steps_to_pose(kin.pose_to_steps(p));
    CHECK_NEAR(back.theta_rad, p.theta_rad, 0.0005, "theta roundtrip");
    CHECK_NEAR(back.rho_mm, p.rho_mm, 0.03, "rho roundtrip");
    ++g_passed;
}

void test_coupling_compensation_and_anti_windup() {
    zensand::MachineConfig cfg;
    cfg.rho_per_theta_rad_mm = 1.5;  // Simulate mechanical coupling of 1.5 mm/rad
    cfg.enable_anti_windup = true;
    cfg.max_theta_turns = 3.0;
    zensand::PolarKinematics kin(cfg);

    // Roundtrip with coupling compensation enabled
    zensand::PolarPose target{2.0, 40.0};
    auto steps = kin.pose_to_steps(target);
    // Motor rho must back off by 2.0 * 1.5 = 3.0 mm -> net motor target 37.0 mm
    CHECK_NEAR(static_cast<double>(steps.rho_steps) / cfg.rho_steps_per_mm(), 37.0, 0.03, "coupling compensation");
    auto recovered = kin.steps_to_pose(steps);
    CHECK_NEAR(recovered.rho_mm, 40.0, 0.03, "coupling inverse recovery");

    // Anti-windup keeps excessive theta within [-3*2pi, +3*2pi]
    const double wrapped_outer = kin.apply_anti_windup(2.8 * zensand::kTwoPi, 5.2 * zensand::kTwoPi, 50.0);
    CHECK(std::abs(wrapped_outer) <= 3.0 * zensand::kTwoPi + 1e-6, "outer anti-windup bounded");

    // Near center (rho <= 1.5 mm), safely unwinds to [-pi, +pi]
    const double wrapped_center = kin.apply_anti_windup(2.9 * zensand::kTwoPi, 10.25 * zensand::kTwoPi, 0.5);
    CHECK(std::abs(wrapped_center) <= zensand::kPi + 1e-6, "center unwind to [-pi, pi]");
    ++g_passed;
}

void test_chord_subdivision_accuracy() {
    zensand::MachineConfig cfg;
    cfg.max_chord_error_mm = 0.25;
    zensand::PolarKinematics kin(cfg);

    // 180-degree arc at outer rim R = 88 mm -> true arc length = pi * 88 = 276.46 mm
    zensand::PolarPose a{0.0, 88.0};
    zensand::PolarPose b{zensand::kPi, 88.0};
    auto sub = kin.subdivide_segment(a, b);
    CHECK(sub.size() >= 60, "Large outer arc must subdivide finely");

    // Check every micro-segment's sagitta <= max_chord_error_mm
    zensand::PolarPose prev = a;
    for (const auto& cur : sub) {
        const double dphi = std::abs(cur.theta_rad - prev.theta_rad);
        const double sagitta = 88.0 * (1.0 - std::cos(0.5 * dphi));
        CHECK(sagitta <= cfg.max_chord_error_mm + 1e-6, "Sagitta exceeds chord tolerance");
        prev = cur;
    }

    const double len = kin.segment_length_mm(a, b);
    CHECK_NEAR(len, zensand::kPi * 88.0, 0.5, "Subdivided semicircle length matches pi*R");
    ++g_passed;
}

void test_trapezoid_and_dda_step_accuracy() {
    zensand::MachineConfig cfg;
    zensand::MotionPlanner planner(cfg);

    // 1. Trapezoidal profile (long move reaches cruise)
    auto trap = planner.plan_trapezoid(50.0, 6.0, 12.0, 0.0, 0.0);
    CHECK(trap.t_cruise_s > 0.0, "Long move should have cruise phase");
    CHECK_NEAR(trap.v_peak_mm_s, 6.0, 1e-6, "Cruise peak speed");
    CHECK_NEAR(trap.position_at(trap.total_time_s()), 50.0, 1e-5, "Final position matches distance");
    CHECK_NEAR(trap.velocity_at(0.0), 0.0, 1e-6, "Start velocity");
    CHECK_NEAR(trap.velocity_at(trap.total_time_s()), 0.0, 1e-6, "End velocity");

    // 2. Triangular profile (short move never hits v_max)
    auto tri = planner.plan_trapezoid(1.0, 10.0, 12.0, 0.0, 0.0);
    CHECK_NEAR(tri.t_cruise_s, 0.0, 1e-9, "Short move should be triangular");
    CHECK(tri.v_peak_mm_s < 10.0, "Peak speed below vmax");
    CHECK_NEAR(tri.position_at(tri.total_time_s()), 1.0, 1e-5, "Triangular final position");

    // 3. Full trajectory -> DDA step pulse generation has ZERO accumulated step error
    std::vector<zensand::ThrPoint> traj = {
        {0.0, 0.1},
        {zensand::kPi * 0.5, 0.5},
        {zensand::kPi, 0.8},
        {zensand::kPi * 1.5, 0.3},
    };
    auto moves = planner.plan_trajectory(traj, {0.0, 0.0}, 1.0);
    CHECK(!moves.empty(), "Trajectory produced moves");

    int64_t th_pos = 0;
    int64_t rh_pos = 0;
    uint64_t cur_t = 0;
    for (const auto& m : moves) {
        auto events = planner.generate_step_events(m, cur_t);
        uint64_t prev_ts = cur_t;
        for (const auto& ev : events) {
            CHECK(ev.timestamp_us >= prev_ts, "Timestamps must be monotonic non-decreasing");
            prev_ts = ev.timestamp_us;
            th_pos += ev.theta_dir;
            rh_pos += ev.rho_dir;
        }
        cur_t = prev_ts;
    }

    CHECK(th_pos == moves.back().end_steps.theta_steps, "Exact theta step count preserved");
    CHECK(rh_pos == moves.back().end_steps.rho_steps, "Exact rho step count preserved");
    ++g_passed;
}

void test_homing_fsm_nominal_and_faults() {
    zensand::MachineConfig cfg;
    cfg.hall_debounce_samples = 3;
    cfg.home_rho_timeout_s = 10.0;
    cfg.home_theta_timeout_s = 110.0;
    cfg.home_backoff_mm = 4.0;
    cfg.home_backoff_rad = 0.15;

    // 1. Nominal homing with simulated glitch rejection
    zensand::HomingController hc(cfg);
    hc.start();
    double sim_rho = 20.0;
    double sim_theta = 0.5;
    bool zeroed_rho = false;
    bool zeroed_theta = false;
    const double dt = 0.05;

    for (int step = 0; step < 4000 && !hc.is_homed(); ++step) {
        // Inject single-sample magnetic noise spike at step 5 — must be rejected by debounce!
        bool hall_rho = (sim_rho <= 0.0) || (step == 5);
        bool hall_theta = (std::fmod(sim_theta, zensand::kTwoPi) >= 3.10 &&
                           std::fmod(sim_theta, zensand::kTwoPi) <= 3.25);

        auto cmd = hc.tick(dt, hall_theta, hall_rho);
        CHECK(!cmd.faulted, "Nominal homing must not fault: " + hc.fault_reason());
        if (cmd.zero_rho_counter) {
            zeroed_rho = true;
            sim_rho = 0.0;
        }
        if (cmd.zero_theta_counter) {
            zeroed_theta = true;
        }
        sim_rho += cmd.rho_vel_mm_s * dt;
        sim_theta += cmd.theta_vel_rad_s * dt;
    }
    CHECK(hc.is_homed(), "Homing should complete");
    CHECK(zeroed_rho && zeroed_theta, "Both axes must emit zero-counter pulse");

    // 2. Rho Hall sensor disconnected -> must fault before timeout
    zensand::HomingController hc_fault(cfg);
    hc_fault.start();
    bool faulted = false;
    for (int i = 0; i < 400; ++i) {
        auto cmd = hc_fault.tick(0.05, false, false);
        if (cmd.faulted) {
            faulted = true;
            break;
        }
    }
    CHECK(faulted && hc_fault.state() == zensand::HomingState::kFaultTimeout,
          "Disconnected rho sensor must trigger timeout fault");
    ++g_passed;
}

void test_all_12_patterns() {
    const auto& catalog = zensand::PatternLibrary::list();
    CHECK(catalog.size() == 12, "Must provide exactly 12 built-in patterns");

    std::set<std::string> slugs;
    zensand::MachineConfig cfg;
    zensand::MotionPlanner planner(cfg);

    for (const auto& meta : catalog) {
        CHECK(slugs.insert(meta.slug).second, "Duplicate pattern slug: " + meta.slug);
        auto pts = zensand::PatternLibrary::generate_default(meta.id);
        CHECK(pts.size() >= 100, "Pattern has too few points: " + meta.slug);

        for (const auto& p : pts) {
            CHECK(std::isfinite(p.theta_rad) && std::isfinite(p.rho_norm),
                  "Non-finite point in " + meta.slug);
            CHECK(p.rho_norm >= 0.0 && p.rho_norm <= 1.0,
                  "Rho out of [0,1] in " + meta.slug);
        }

        // Roundtrip serialize -> parse
        const std::string thr_text = zensand::ThrParser::serialize(pts, meta.name_en, meta.description_en);
        auto parsed = zensand::ThrParser::parse_string(thr_text, cfg, zensand::RhoOutOfRangePolicy::kReject);
        CHECK(parsed.ok, "Roundtrip .thr parse failed for " + meta.slug);
        CHECK(parsed.points.size() == pts.size(), "Roundtrip point count mismatch for " + meta.slug);
        CHECK(parsed.stats.total_cartesian_length_mm > 200.0, "Pattern path too short: " + meta.slug);

        // Verify motion planner accepts pattern without exceeding rho_max_mm
        auto moves = planner.plan_trajectory(parsed.points, {0.0, 0.0}, 1.0);
        CHECK(!moves.empty(), "Planner produced empty move list for " + meta.slug);
        for (const auto& m : moves) {
            CHECK(m.to.rho_mm >= -1e-6 && m.to.rho_mm <= cfg.rho_max_mm + 1e-6,
                  "Planned move violated rho limit in " + meta.slug);
        }
    }
    ++g_passed;
}

void test_phase1_upstream_csv_ingestion(const std::string& csv_path, bool is_spiral) {
    std::ifstream ifs(csv_path);
    if (!ifs.is_open()) {
        std::cout << "[SKIP] Upstream CSV not provided at " << csv_path << "\n";
        return;
    }

    zensand::MachineConfig cfg;
    std::vector<zensand::ThrPoint> pts;
    std::string line;
    std::getline(ifs, line);  // skip header
    while (std::getline(ifs, line)) {
        if (line.empty()) continue;
        std::stringstream ss(line);
        std::string tok;
        std::vector<std::string> cols;
        while (std::getline(ss, tok, ',')) cols.push_back(tok);
        if (is_spiral && cols.size() >= 4) {
            double rho_mm = std::stod(cols[2]);
            double theta_deg = std::stod(cols[3]);
            pts.push_back({theta_deg * zensand::kPi / 180.0, rho_mm / cfg.rho_max_mm});
        } else if (!is_spiral && cols.size() >= 3) {
            double rho_mm = std::stod(cols[1]);
            double theta_deg = std::stod(cols[2]);
            pts.push_back({theta_deg * zensand::kPi / 180.0, rho_mm / cfg.rho_max_mm});
        }
    }

    CHECK(!pts.empty(), "Failed to read upstream Phase 1 CSV: " + csv_path);
    zensand::MotionPlanner planner(cfg);
    auto moves = planner.plan_trajectory(pts, {pts.front().theta_rad, pts.front().rho_norm * cfg.rho_max_mm});
    CHECK(!moves.empty(), "Failed to plan upstream Phase 1 CSV trajectory");

    double total_time = 0.0;
    for (const auto& m : moves) {
        total_time += m.profile.total_time_s();
        CHECK(m.to.rho_mm >= 0.0 && m.to.rho_mm <= cfg.rho_max_mm + 1e-6, "Phase 1 trajectory within 0..88mm");
    }
    std::cout << "[INFO] Verified Phase 1 CSV (" << csv_path << "): "
              << pts.size() << " poses -> " << moves.size() << " planned segments, real-time duration "
              << total_time << " s\n";
    ++g_passed;
}

}  // namespace

int main(int argc, char** argv) {
    test_thr_parser_valid_and_comments();
    test_thr_parser_malformed_lines();
    test_phase1_kinematics_ratios();
    test_coupling_compensation_and_anti_windup();
    test_chord_subdivision_accuracy();
    test_trapezoid_and_dda_step_accuracy();
    test_homing_fsm_nominal_and_faults();
    test_all_12_patterns();

    if (argc >= 3) {
        test_phase1_upstream_csv_ingestion(argv[1], true);
        test_phase1_upstream_csv_ingestion(argv[2], false);
    }

    std::cout << "ZenSand Core C++17 Tests: " << g_passed << " passed, " << g_failed << " failed.\n";
    return (g_failed == 0) ? 0 : 1;
}
