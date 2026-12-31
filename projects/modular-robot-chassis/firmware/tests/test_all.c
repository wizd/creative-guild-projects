/**
 * @file test_all.c
 * @brief Native host unit tests + closed-loop physics simulation for R150 firmware.
 */
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

#include "board_config.h"
#include "pid_controller.h"
#include "kinematics.h"
#include "motor_driver.h"
#include "ultrasonic.h"
#include "ir_line.h"
#include "remote_ctrl.h"

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

static int g_passed = 0;

#define ASSERT_NEAR(actual, expected, tol) do { \
    float _a = (float)(actual); \
    float _e = (float)(expected); \
    if (fabsf(_a - _e) > (float)(tol)) { \
        fprintf(stderr, "FAIL %s:%d: %s = %.6f, expected %.6f (+/- %.6f)\n", \
                __FILE__, __LINE__, #actual, _a, _e, (float)(tol)); \
        return 1; \
    } \
} while (0)

#define RUN_TEST(fn) do { \
    int _rc = fn(); \
    if (_rc != 0) { \
        fprintf(stderr, "[FAIL] %s\n", #fn); \
        return 1; \
    } \
    g_passed++; \
    printf("[PASS] %s\n", #fn); \
} while (0)

/* 1. Closed-loop PID velocity convergence + anti-windup test */
static int test_pid_velocity_convergence(void) {
    pid_ctrl_t pid;
    pid_init(&pid, 0.008f, 0.025f, 0.0005f, -1.0f, 1.0f);
    pid_set_feedforward(&pid, 0.0055f);

    /* Simulate first-order N20 motor + wheel inertia: tau = 0.08s, K_dc = 185 RPM / unit duty */
    float rpm = 0.0f;
    const float target_rpm = 120.0f;
    const float dt = R150_CONTROL_DT_S;
    for (int step = 0; step < 150; ++step) {
        float u = pid_compute(&pid, target_rpm, rpm, dt);
        assert(u >= -1.0f && u <= 1.0f);
        float steady_rpm = 185.0f * u;
        rpm += (steady_rpm - rpm) * (dt / 0.08f);
    }
    ASSERT_NEAR(rpm, target_rpm, 2.0f);

    /* Step down to reverse -80 RPM */
    for (int step = 0; step < 150; ++step) {
        float u = pid_compute(&pid, -80.0f, rpm, dt);
        float steady_rpm = 185.0f * u;
        rpm += (steady_rpm - rpm) * (dt / 0.08f);
    }
    ASSERT_NEAR(rpm, -80.0f, 2.0f);

    /* Verify anti-windup under stalled motor (measurement pinned at 0) */
    pid_reset(&pid);
    for (int step = 0; step < 500; ++step) {
        (void)pid_compute(&pid, 500.0f, 0.0f, dt);
    }
    assert(pid.integral <= pid.integral_max + 1e-5f);
    return 0;
}

/* 2. Differential drive kinematics & odometry integration (straight + 90-deg spin + arc) */
static int test_kinematics_odometry(void) {
    diff_drive_t dd;
    diff_drive_init(&dd, R150_WHEEL_DIAMETER_M, R150_WHEELBASE_M, R150_DEFAULT_TICKS_PER_REV);

    /* Straight line: 1 full wheel revolution on both wheels */
    const float expected_circ = (float)M_PI * R150_WHEEL_DIAMETER_M;
    for (int i = 0; i < 100; ++i) {
        diff_drive_update_from_ticks(&dd, 28, 28, 0.02f);
    }
    ASSERT_NEAR(dd.x_m, expected_circ, 0.0005f);
    ASSERT_NEAR(dd.y_m, 0.0f, 0.0005f);
    ASSERT_NEAR(dd.theta_rad, 0.0f, 0.001f);

    /* Inverse kinematics round-trip */
    float l_rpm = 0.0f, r_rpm = 0.0f;
    diff_drive_twist_to_rpm(&dd, 0.30f, 1.0f, &l_rpm, &r_rpm);
    assert(r_rpm > l_rpm);

    /* Pure in-place CCW rotation: check angle wrapping & accuracy */
    diff_drive_reset_odometry(&dd);
    const float arc_for_90deg = (float)(0.5 * M_PI) * (0.5f * R150_WHEELBASE_M);
    const int32_t ticks_90 = (int32_t)lroundf((arc_for_90deg / expected_circ) * (float)R150_DEFAULT_TICKS_PER_REV);
    diff_drive_update_from_ticks(&dd, -ticks_90, +ticks_90, 0.5f);
    ASSERT_NEAR(dd.x_m, 0.0f, 0.001f);
    ASSERT_NEAR(dd.y_m, 0.0f, 0.001f);
    ASSERT_NEAR(dd.theta_rad, (float)(M_PI / 2.0), 0.01f);
    ASSERT_NEAR(diff_drive_wrap_angle(3.5f * (float)M_PI), -0.5f * (float)M_PI, 1e-4f);
    return 0;
}

/* 3. Dual Motor Driver PWM mapping for DRV8833 & L298N */
static int test_motor_pwm_mapping(void) {
    /* DRV8833 forward 50% (slow-decay: IN1=1023, IN2=511) */
    motor_pwm_cmd_t c = motor_compute_pwm(MOTOR_DRIVER_DRV8833, 0.5f, 1023, true);
    assert(c.in1_duty == 1023 && c.in2_duty == 511);

    /* DRV8833 reverse 100% */
    c = motor_compute_pwm(MOTOR_DRIVER_DRV8833, -1.0f, 1023, true);
    assert(c.in1_duty == 0 && c.in2_duty == 1023);

    /* DRV8833 zero with active brake vs coast */
    c = motor_compute_pwm(MOTOR_DRIVER_DRV8833, 0.0f, 1023, true);
    assert(c.in1_duty == 1023 && c.in2_duty == 1023);
    c = motor_compute_pwm(MOTOR_DRIVER_DRV8833, 0.0f, 1023, false);
    assert(c.in1_duty == 0 && c.in2_duty == 0);

    /* L298N forward & reverse */
    c = motor_compute_pwm(MOTOR_DRIVER_L298N, 0.75f, 1023, false);
    assert(c.in1_duty == 1 && c.in2_duty == 0 && c.en_duty == 767);
    c = motor_compute_pwm(MOTOR_DRIVER_L298N, -0.5f, 1023, false);
    assert(c.in1_duty == 0 && c.in2_duty == 1 && c.en_duty == 512);
    return 0;
}

/* 4. HC-SR04 echo math, median outlier rejection & obstacle avoidance FSM */
static int test_ultrasonic_and_avoidance(void) {
    /* 1749 us -> ~30.0 cm */
    ASSERT_NEAR(sonar_echo_us_to_cm(1749), 30.0f, 0.2f);
    ASSERT_NEAR(sonar_echo_us_to_cm(30000), SONAR_MAX_CM, 0.1f);

    /* Median filter rejects single 399 cm and 3 cm glitches */
    sonar_filter_t f;
    sonar_filter_init(&f);
    sonar_filter_push(&f, 45.0f);
    sonar_filter_push(&f, 399.0f); /* spike */
    sonar_filter_push(&f, 44.0f);
    sonar_filter_push(&f, 3.0f);   /* spike */
    float med = sonar_filter_push(&f, 46.0f);
    ASSERT_NEAR(med, 45.0f, 0.01f);

    /* Avoidance FSM: clear -> slow -> back up -> turn away from left obstacle -> clear */
    avoid_fsm_t fsm;
    avoid_fsm_init(&fsm, 0.28f);
    avoid_cmd_t cmd = avoid_fsm_step(&fsm, 100.0f, false, false, 0.02f);
    assert(cmd.state == AVOID_STATE_CLEAR && cmd.v_linear_mps > 0.25f);

    cmd = avoid_fsm_step(&fsm, 30.0f, false, false, 0.02f);
    assert(cmd.state == AVOID_STATE_SLOW_DOWN && cmd.v_linear_mps < 0.20f);

    /* Trigger close obstacle with left IR blocked -> must back up then turn right (-omega) */
    cmd = avoid_fsm_step(&fsm, 15.0f, true, false, 0.02f);
    assert(cmd.state == AVOID_STATE_BACKING_UP && cmd.v_linear_mps < 0.0f);

    for (int i = 0; i < 20; ++i) {
        cmd = avoid_fsm_step(&fsm, 18.0f, true, false, 0.02f);
    }
    assert(cmd.state == AVOID_STATE_TURNING && cmd.omega_radps < -1.0f);

    /* After turning into clear space, resume cruising */
    for (int i = 0; i < 35; ++i) {
        cmd = avoid_fsm_step(&fsm, 80.0f, false, false, 0.02f);
    }
    assert(cmd.state == AVOID_STATE_CLEAR && cmd.v_linear_mps > 0.25f);
    return 0;
}

/* 5. 5-ch IR PCF8574 decoding, centroid math, curved tracking & lost-line recovery */
static int test_ir_line_following(void) {
    /* PCF8574 decode: P2=line center (active high), P5=obs_L tripped (active low -> 0), P7=btn pressed (0) */
    uint8_t raw = (1U << 2) | (1U << 6); /* P5=0 (obs_L), P6=1 (clear), P7=0 (btn pressed) */
    ir_sensor_frame_t fr = ir_decode_pcf8574_byte(raw, false, true);
    assert(fr.line_bits == 0x04 && fr.obs_left && !fr.obs_right && fr.mode_btn_pressed);

    float err = 99.0f;
    assert(ir_compute_line_error(0b00100, &err) && fabsf(err - 0.0f) < 1e-4f);
    assert(ir_compute_line_error(0b00011, &err) && fabsf(err - (-1.5f)) < 1e-4f);
    assert(ir_compute_line_error(0b10000, &err) && fabsf(err - (+2.0f)) < 1e-4f);
    assert(!ir_compute_line_error(0b00000, &err));

    line_follower_t lf;
    line_follower_init(&lf, 0.24f);
    /* Line on left (bit 0) -> positive CCW omega to turn left */
    line_follow_cmd_t lc = line_follower_step(&lf, 0b00001, 100.0f, 0.02f);
    assert(lc.line_detected && lc.omega_radps > 0.5f && lc.v_linear_mps > 0.05f);

    /* Line lost -> spins toward last seen side (+omega) then stops after timeout */
    lc = line_follower_step(&lf, 0b00000, 100.0f, 0.02f);
    assert(!lc.line_detected && lc.omega_radps > 1.0f);
    for (int i = 0; i < 90; ++i) {
        lc = line_follower_step(&lf, 0b00000, 100.0f, 0.02f);
    }
    assert(fabsf(lc.v_linear_mps) < 1e-4f && fabsf(lc.omega_radps) < 1e-4f);

    /* Ultrasonic emergency pause (<15 cm) halts line following immediately */
    lc = line_follower_step(&lf, 0b00100, 10.0f, 0.02f);
    assert(fabsf(lc.v_linear_mps) < 1e-4f && fabsf(lc.omega_radps) < 1e-4f);
    return 0;
}

/* 6. WiFi/BLE remote control parser + joystick expo shaping + 500 ms watchdog failsafe */
static int test_remote_protocol_and_watchdog(void) {
    remote_cmd_t cmd;

    /* Compact BLE packets */
    assert(remote_parse_packet("J:0.50,-0.80,0.60", 17, &cmd));
    assert(cmd.type == REMOTE_CMD_JOYSTICK);
    ASSERT_NEAR(cmd.joy_x, 0.50f, 1e-3f);
    ASSERT_NEAR(cmd.joy_y, -0.80f, 1e-3f);
    ASSERT_NEAR(cmd.speed_limit, 0.60f, 1e-3f);

    assert(remote_parse_packet("M:LINE_FOLLOW", 13, &cmd));
    assert(cmd.type == REMOTE_CMD_SET_MODE && cmd.mode == 3);

    assert(remote_parse_packet("STOP", 4, &cmd) && cmd.type == REMOTE_CMD_ESTOP);
    assert(remote_parse_packet("RST", 3, &cmd) && cmd.type == REMOTE_CMD_ODOM_RESET);

    /* JSON WebSocket packets */
    const char *j_joy = "{\"type\":\"joy\",\"x\":-0.5,\"y\":1.0,\"speed\":0.8}";
    assert(remote_parse_packet(j_joy, strlen(j_joy), &cmd));
    assert(cmd.type == REMOTE_CMD_JOYSTICK);
    ASSERT_NEAR(cmd.joy_x, -0.5f, 1e-3f);
    ASSERT_NEAR(cmd.joy_y, 1.0f, 1e-3f);

    const char *j_pid = "{\"type\":\"pid\",\"kp\":0.012,\"ki\":0.02,\"kd\":0.001}";
    assert(remote_parse_packet(j_pid, strlen(j_pid), &cmd));
    assert(cmd.type == REMOTE_CMD_SET_PID);
    ASSERT_NEAR(cmd.kp, 0.012f, 1e-4f);

    /* Watchdog timeout kills output after >500 ms */
    remote_state_t st;
    remote_state_init(&st, 500, 0.45f, 3.0f);
    remote_apply_joystick(&st, 0.0f, 1.0f, 1.0f, 1000);

    float v = 0.0f, w = 0.0f;
    assert(remote_get_twist(&st, 1200, &v, &w));
    ASSERT_NEAR(v, 0.45f, 1e-3f);
    ASSERT_NEAR(w, 0.0f, 1e-3f);

    /* Inside deadzone -> zero */
    remote_apply_joystick(&st, 0.03f, -0.04f, 1.0f, 1300);
    assert(remote_get_twist(&st, 1400, &v, &w));
    ASSERT_NEAR(v, 0.0f, 1e-4f);
    ASSERT_NEAR(w, 0.0f, 1e-4f);

    /* Expired at t = 1900 (600 ms > 500 ms) */
    assert(!remote_get_twist(&st, 1900, &v, &w));
    ASSERT_NEAR(v, 0.0f, 1e-4f);
    ASSERT_NEAR(w, 0.0f, 1e-4f);
    return 0;
}

int main(void) {
    printf("=== R150 Modular Robot Firmware Unit & Closed-Loop Simulation Tests ===\n");
    RUN_TEST(test_pid_velocity_convergence);
    RUN_TEST(test_kinematics_odometry);
    RUN_TEST(test_motor_pwm_mapping);
    RUN_TEST(test_ultrasonic_and_avoidance);
    RUN_TEST(test_ir_line_following);
    RUN_TEST(test_remote_protocol_and_watchdog);
    printf("=== ALL %d TEST SUITES PASSED ===\n", g_passed);
    return 0;
}
