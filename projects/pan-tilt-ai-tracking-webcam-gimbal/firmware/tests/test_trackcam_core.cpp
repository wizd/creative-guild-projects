#include <cmath>
#include <cstdio>
#include <cstring>
#include <iostream>
#include <string>

#include "tmc2209_uart.hpp"
#include "trackcam/gimbal_controller.hpp"
#include "trackcam/protocol.hpp"

using namespace trackcam;

static int g_passed = 0;
static int g_failed = 0;

#define ASSERT_TRUE(cond, msg)                                                           \
    do {                                                                                 \
        if (!(cond)) {                                                                   \
            std::cerr << "[FAIL] " << __func__ << ": " << (msg) << " (line " << __LINE__ \
                      << ")\n";                                                          \
            ++g_failed;                                                                  \
            return;                                                                      \
        }                                                                                \
    } while (0)

#define PASS_TEST()                                                    \
    do {                                                               \
        std::cout << "[PASS] " << __func__ << "\n";                    \
        ++g_passed;                                                    \
    } while (0)

// 1. PID deadzone suppresses micro-jitter & integral does not wind up
void test_pid_deadzone_and_anti_windup() {
    PidParams p;
    p.kp = 1.5f;
    p.ki = 0.2f;
    p.kd = 0.1f;
    p.deadzone = 0.04f;
    p.integral_limit = 5.0f;
    p.output_limit = 80.0f;
    PidController pid(p);

    // Inside deadzone -> strictly zero output
    for (int i = 0; i < 100; ++i) {
        const float v = pid.update(0.039f * ((i % 2 == 0) ? 1.0f : -1.0f), 35.0f);
        ASSERT_TRUE(std::fabs(v) < 1e-5f, "Jitter inside deadzone must produce 0 velocity");
    }

    // Large sustained error -> integral clamps cleanly and output clamps to output_limit
    float last_v = 0.0f;
    for (int i = 0; i < 2000; ++i) {
        last_v = pid.update(1.0f, 35.0f);
    }
    ASSERT_TRUE(std::fabs(pid.integral()) <= p.integral_limit + 1e-4f, "Integral anti-windup failed");
    ASSERT_TRUE(last_v <= p.output_limit + 1e-4f && last_v > 10.0f, "Output limit clamp failed");
    PASS_TEST();
}

// 2. S-Curve planner respects velocity, acceleration & jerk bounds with zero overshoot
void test_scurve_jerk_accel_velocity_bounds() {
    MotionProfileParams prof;
    prof.max_vel_deg_s = 100.0f;
    prof.max_accel_deg_s2 = 240.0f;
    prof.max_jerk_deg_s3 = 800.0f;

    SCurvePlanner planner(-138.0f, 138.0f, prof);
    planner.reset(0.0f);

    const float target = 90.0f;
    float prev_a = 0.0f;
    float max_seen_v = 0.0f;
    float max_seen_a = 0.0f;
    float max_seen_j = 0.0f;
    float max_pos = 0.0f;

    for (int i = 0; i < 800; ++i) { // 4.0 seconds @ 200 Hz
        const float pos = planner.stepToPosition(target, MechanicalLimits::kControlDt);
        const float v = planner.velocity();
        const float a = planner.acceleration();
        const float j = std::fabs(a - prev_a) / MechanicalLimits::kControlDt;
        prev_a = a;

        max_seen_v = std::max(max_seen_v, std::fabs(v));
        max_seen_a = std::max(max_seen_a, std::fabs(a));
        max_seen_j = std::max(max_seen_j, j);
        max_pos = std::max(max_pos, pos);

        ASSERT_TRUE(std::fabs(v) <= prof.max_vel_deg_s + 0.05f, "Velocity exceeded max_vel");
        ASSERT_TRUE(std::fabs(a) <= prof.max_accel_deg_s2 + 0.05f, "Accel exceeded max_accel");
        ASSERT_TRUE(j <= prof.max_jerk_deg_s3 + 1.0f, "Jerk exceeded max_jerk");
    }

    ASSERT_TRUE(planner.isSettledAt(target, 0.1f, 0.5f), "Planner did not settle at target");
    ASSERT_TRUE(max_pos <= target + 0.25f, "Excessive overshoot on S-curve move");
    ASSERT_TRUE(max_seen_v > 50.0f, "Planner never reached meaningful cruise speed");
    PASS_TEST();
}

// 3. Soft & Hard mechanical limit anti-collision guard during extreme PID tracking
void test_soft_and_hard_limit_collision_guard() {
    GimbalController ctrl;
    // Drive hard +Pan and +Tilt error continuously for 5 seconds
    for (int i = 0; i < 1000; ++i) {
        ctrl.setTrackingError(1.0f, 1.0f, 0.98f);
        const auto t = ctrl.tick();
        ASSERT_TRUE(t.pan_deg <= MechanicalLimits::kPanSoftMaxDeg + 1e-3f, "Pan breached +138 deg soft limit");
        ASSERT_TRUE(t.pan_deg >= MechanicalLimits::kPanSoftMinDeg - 1e-3f, "Pan breached -138 deg soft limit");
        ASSERT_TRUE(t.tilt_deg <= MechanicalLimits::kTiltSoftMaxDeg + 1e-3f, "Tilt breached +58 deg soft limit");
        ASSERT_TRUE(t.tilt_deg >= MechanicalLimits::kTiltTrackMinDeg - 1e-3f, "Tilt breached -30 deg tracking floor");
    }
    // Now drive hard -Pan and -Tilt error continuously for 5 seconds
    for (int i = 0; i < 1000; ++i) {
        ctrl.setTrackingError(-1.0f, -1.0f, 0.98f);
        const auto t = ctrl.tick();
        ASSERT_TRUE(t.pan_deg >= MechanicalLimits::kPanSoftMinDeg - 1e-3f, "Pan breached -138 deg soft limit");
        ASSERT_TRUE(t.tilt_deg >= MechanicalLimits::kTiltTrackMinDeg - 1e-3f,
                    "Tracking must never dive below -30 deg into privacy travel");
    }
    PASS_TEST();
}

// 4. Closed-loop 200 Hz PID tracking converges smoothly onto moving virtual subject
void test_closed_loop_tracking_convergence() {
    GimbalController ctrl;
    const float subject_pan = 32.0f;
    const float subject_tilt = 14.0f;

    for (int i = 0; i < 800; ++i) { // 4.0 seconds
        const auto& cur = ctrl.telemetry();
        const float err_x = (subject_pan - cur.pan_deg) / 35.0f;
        const float err_y = (subject_tilt - cur.tilt_deg) / 22.5f;
        ctrl.setTrackingError(err_x, err_y, 0.95f);
        ctrl.tick();
    }
    const auto& t = ctrl.telemetry();
    ASSERT_TRUE(t.state == GimbalState::TRACKING, "Expected TRACKING state");
    ASSERT_TRUE(std::fabs(t.pan_deg - subject_pan) < 2.0f, "Pan failed to converge within deadzone");
    ASSERT_TRUE(std::fabs(t.tilt_deg - subject_tilt) < 1.5f, "Tilt failed to converge within deadzone");
    PASS_TEST();
}

// 5. Three one-click presets (Face / Whiteboard / Desk) + custom save
void test_presets_and_save() {
    GimbalController ctrl;
    ASSERT_TRUE(ctrl.recallPreset(2), "Recall Whiteboard preset failed");
    for (int i = 0; i < 600; ++i) ctrl.tick();
    ASSERT_TRUE(std::fabs(ctrl.telemetry().pan_deg - 45.0f) < 0.2f, "Whiteboard Pan mismatch");
    ASSERT_TRUE(std::fabs(ctrl.telemetry().tilt_deg - 12.0f) < 0.2f, "Whiteboard Tilt mismatch");

    ASSERT_TRUE(ctrl.recallPreset(3), "Recall Desk preset failed");
    for (int i = 0; i < 600; ++i) ctrl.tick();
    ASSERT_TRUE(std::fabs(ctrl.telemetry().pan_deg - 0.0f) < 0.2f, "Desk Pan mismatch");
    ASSERT_TRUE(std::fabs(ctrl.telemetry().tilt_deg - (-28.0f)) < 0.2f, "Desk Tilt mismatch");

    // Save out-of-bounds preset -> must clamp safely
    ASSERT_TRUE(ctrl.savePreset(2, 200.0f, -85.0f), "Save preset failed");
    ASSERT_TRUE(ctrl.preset(2).pan_deg == MechanicalLimits::kPanSoftMaxDeg, "Saved Pan not clamped");
    ASSERT_TRUE(ctrl.preset(2).tilt_deg == MechanicalLimits::kTiltTrackMinDeg, "Saved Tilt not clamped");
    PASS_TEST();
}

// 6. Hardware button double-click enters Privacy -90 deg park and disables Tilt motor
void test_double_click_privacy_and_tilt_isolation() {
    GimbalController ctrl;
    ctrl.gotoAngles(30.0f, 20.0f);
    for (int i = 0; i < 400; ++i) ctrl.tick();

    // Click 1: press 40ms, release 60ms
    for (int i = 0; i < 8; ++i) { ctrl.updatePrivacyButton(true); ctrl.tick(); }
    for (int i = 0; i < 12; ++i) { ctrl.updatePrivacyButton(false); ctrl.tick(); }
    // Click 2 within 400ms window: press 40ms, release
    for (int i = 0; i < 8; ++i) { ctrl.updatePrivacyButton(true); ctrl.tick(); }
    for (int i = 0; i < 8; ++i) { ctrl.updatePrivacyButton(false); ctrl.tick(); }

    ASSERT_TRUE(ctrl.state() == GimbalState::PRIVACY_PARKING, "Double-click did not enter PRIVACY_PARKING");

    // Let gimbal smoothly bow down to -90 deg
    for (int i = 0; i < 800; ++i) ctrl.tick();
    const auto& t = ctrl.telemetry();
    ASSERT_TRUE(t.state == GimbalState::PRIVACY_PARKED, "Did not reach PRIVACY_PARKED");
    ASSERT_TRUE(std::fabs(t.pan_deg) < 0.2f, "Privacy park Pan must center to 0 deg");
    ASSERT_TRUE(std::fabs(t.tilt_deg - (-90.0f)) < 0.2f, "Privacy park Tilt must reach -90 deg");
    ASSERT_TRUE(!t.tilt_motor_enabled, "Tilt motor MUST be isolated/disabled in PRIVACY_PARKED");

    // Tracking input while parked must be ignored
    ctrl.setTrackingError(0.8f, 0.5f, 1.0f);
    ctrl.tick();
    ASSERT_TRUE(ctrl.state() == GimbalState::PRIVACY_PARKED, "Tracking must not wake Privacy mode");

    // Explicit wake returns cleanly to Face preset (0, 0)
    ctrl.setPrivacyMode(false);
    for (int i = 0; i < 800; ++i) ctrl.tick();
    ASSERT_TRUE(ctrl.telemetry().tilt_motor_enabled, "Tilt motor must re-enable after exiting Privacy");
    ASSERT_TRUE(std::fabs(ctrl.telemetry().tilt_deg) < 0.2f, "Did not return to 0 deg after Privacy exit");
    PASS_TEST();
}

// 7. Hall-effect homing & unexpected mid-flight endstop fault protection
void test_hall_homing_and_fault_guard() {
    GimbalController ctrl;
    ctrl.startHoming();
    for (int i = 0; i < 40; ++i) ctrl.tick();
    ASSERT_TRUE(ctrl.state() == GimbalState::HOMING, "Should remain HOMING until Hall triggers");

    ctrl.updateHallSensors(true, true);
    ctrl.tick();
    ASSERT_TRUE(ctrl.state() == GimbalState::IDLE, "Should finish HOMING into IDLE");
    ASSERT_TRUE(std::fabs(ctrl.telemetry().pan_deg) < 1e-4f && std::fabs(ctrl.telemetry().tilt_deg) < 1e-4f,
                "Homing must zero coordinates");

    // Clear hall sensors, move near +138 deg endstop, then simulate unexpected Hall trip
    ctrl.updateHallSensors(false, false);
    ctrl.gotoAngles(135.0f, 0.0f);
    for (int i = 0; i < 700; ++i) ctrl.tick();
    ctrl.updateHallSensors(true, false);
    ctrl.tick();
    ASSERT_TRUE(ctrl.state() == GimbalState::FAULT, "Unexpected Hall trigger near endstop must trigger FAULT");
    ASSERT_TRUE(!ctrl.telemetry().pan_motor_enabled && !ctrl.telemetry().tilt_motor_enabled,
                "FAULT must immediately disable both motor drivers");

    ctrl.updateHallSensors(false, false);
    ctrl.clearFault();
    ASSERT_TRUE(ctrl.state() == GimbalState::IDLE, "CLEAR_FAULT must restore IDLE");
    PASS_TEST();
}

// 8. USB-CDC / WebSerial protocol parsing, telemetry JSON & fuzz resistance
void test_protocol_and_tmc2209_crc() {
    GimbalController ctrl;
    char out[256];

    ASSERT_TRUE(ProtocolHandler::processLine("PING", ctrl, out, sizeof(out)), "PING failed");
    ASSERT_TRUE(std::strncmp(out, "PONG", 4) == 0, "Expected PONG");

    ASSERT_TRUE(ProtocolHandler::processLine("SET_PID 1.8 0.1 0.15 0.03 120 280 950", ctrl, out, sizeof(out)),
                "SET_PID valid failed");
    ASSERT_TRUE(ProtocolHandler::processLine("PRESET 2", ctrl, out, sizeof(out)), "PRESET 2 failed");
    ASSERT_TRUE(ProtocolHandler::processLine("PRIVACY 1", ctrl, out, sizeof(out)), "PRIVACY 1 failed");
    ASSERT_TRUE(ProtocolHandler::processLine("STATUS", ctrl, out, sizeof(out)), "STATUS failed");
    ASSERT_TRUE(std::strstr(out, "\"state\":\"PRIVACY_PARKING\"") != nullptr, "JSON telemetry missing state");

    // Malformed / out-of-range / fuzz inputs must be safely rejected
    ASSERT_TRUE(!ProtocolHandler::processLine("PRESET 99", ctrl, out, sizeof(out)), "Out-of-range preset accepted");
    ASSERT_TRUE(!ProtocolHandler::processLine("TRACK nan 0.1 1.0", ctrl, out, sizeof(out)), "NaN accepted");
    ASSERT_TRUE(!ProtocolHandler::processLine("PRIVACY 2", ctrl, out, sizeof(out)), "Invalid privacy arg accepted");
    ASSERT_TRUE(!ProtocolHandler::processLine("DROP TABLE; --", ctrl, out, sizeof(out)), "Unknown cmd accepted");
    std::string huge(300, 'A');
    ASSERT_TRUE(!ProtocolHandler::processLine(huge.c_str(), ctrl, out, sizeof(out)), "Oversized line accepted");

    // TMC2209 UART datagram CRC8 check
    auto pkt = Tmc2209Protocol::buildWriteDatagram(0x00, Tmc2209Protocol::kRegGconf, 0x000000C1);
    ASSERT_TRUE(pkt[0] == 0x05 && pkt[2] == 0x80, "TMC2209 header invalid");
    ASSERT_TRUE(pkt[7] == Tmc2209Protocol::crc8(pkt.data(), 7), "TMC2209 CRC8 mismatch");
    ASSERT_TRUE(Tmc2209Protocol::currentMaToCs(350) == 10, "Pan 350mA CS calculation check");
    PASS_TEST();
}

int main() {
    test_pid_deadzone_and_anti_windup();
    test_scurve_jerk_accel_velocity_bounds();
    test_soft_and_hard_limit_collision_guard();
    test_closed_loop_tracking_convergence();
    test_presets_and_save();
    test_double_click_privacy_and_tilt_isolation();
    test_hall_homing_and_fault_guard();
    test_protocol_and_tmc2209_crc();

    std::cout << "\nTrackCam Core Test Summary: " << g_passed << " passed, " << g_failed << " failed.\n";
    return g_failed == 0 ? 0 : 1;
}
