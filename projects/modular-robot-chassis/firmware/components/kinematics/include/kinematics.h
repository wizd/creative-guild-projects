/**
 * @file kinematics.h
 * @brief Differential-drive inverse kinematics and encoder odometry for R150.
 */
#ifndef R150_KINEMATICS_H
#define R150_KINEMATICS_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    float wheel_diameter_m;
    float wheelbase_m;
    int32_t ticks_per_rev;

    /* Pose & twist state */
    float x_m;
    float y_m;
    float theta_rad;
    float v_linear_mps;
    float omega_radps;
    float left_rpm;
    float right_rpm;
} diff_drive_t;

void diff_drive_init(diff_drive_t *dd, float wheel_diameter_m, float wheelbase_m, int32_t ticks_per_rev);
void diff_drive_reset_odometry(diff_drive_t *dd);

/**
 * @brief Update pose and wheel speeds from incremental quadrature encoder ticks.
 */
void diff_drive_update_from_ticks(diff_drive_t *dd, int32_t delta_left_ticks, int32_t delta_right_ticks, float dt_s);

/**
 * @brief Inverse kinematics: robot (v_linear m/s, omega rad/s) -> (left_rpm, right_rpm).
 */
void diff_drive_twist_to_rpm(const diff_drive_t *dd, float v_linear_mps, float omega_radps,
                             float *out_left_rpm, float *out_right_rpm);

/**
 * @brief Normalize angle to (-PI, PI].
 */
float diff_drive_wrap_angle(float rad);

#ifdef __cplusplus
}
#endif

#endif /* R150_KINEMATICS_H */
