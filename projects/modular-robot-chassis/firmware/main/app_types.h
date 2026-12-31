/**
 * @file app_types.h
 * @brief Shared robot operating modes, telemetry, and control structures.
 */
#ifndef R150_APP_TYPES_H
#define R150_APP_TYPES_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    R150_MODE_IDLE = 0,
    R150_MODE_MANUAL = 1,
    R150_MODE_OBSTACLE_AVOID = 2,
    R150_MODE_LINE_FOLLOW = 3,
    R150_MODE_MAX
} r150_mode_t;

typedef struct {
    float kp;
    float ki;
    float kd;
} r150_pid_gains_t;

typedef struct {
    float x_m;
    float y_m;
    float theta_rad;
    float v_linear_mps;
    float omega_radps;
} r150_odom_t;

typedef struct {
    uint32_t timestamp_ms;
    r150_mode_t mode;
    float vbat_v;
    uint8_t batt_pct;
    bool motor_fault;
    float sonar_cm;
    bool obs_left;
    bool obs_right;
    uint8_t line_bits;         /* Bit 0..4 = far-left..far-right */
    float line_error;          /* [-2.0, +2.0] */
    float wheel_l_rpm;
    float wheel_r_rpm;
    float wheel_l_target_rpm;
    float wheel_r_target_rpm;
    r150_odom_t odom;
    r150_pid_gains_t speed_pid;
    uint8_t i2c_addrs[8];
    uint8_t i2c_count;
} r150_telemetry_t;

static inline const char *r150_mode_to_str(r150_mode_t mode) {
    switch (mode) {
        case R150_MODE_IDLE:           return "IDLE";
        case R150_MODE_MANUAL:         return "MANUAL";
        case R150_MODE_OBSTACLE_AVOID: return "OBSTACLE_AVOID";
        case R150_MODE_LINE_FOLLOW:    return "LINE_FOLLOW";
        default:                       return "IDLE";
    }
}

#ifdef __cplusplus
}
#endif

#endif /* R150_APP_TYPES_H */
