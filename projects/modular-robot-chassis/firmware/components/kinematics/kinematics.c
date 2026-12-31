#include "kinematics.h"
#include <math.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

float diff_drive_wrap_angle(float rad) {
    const float two_pi = (float)(2.0 * M_PI);
    while (rad > (float)M_PI)  rad -= two_pi;
    while (rad <= -(float)M_PI) rad += two_pi;
    return rad;
}

void diff_drive_init(diff_drive_t *dd, float wheel_diameter_m, float wheelbase_m, int32_t ticks_per_rev) {
    if (!dd) return;
    dd->wheel_diameter_m = wheel_diameter_m;
    dd->wheelbase_m = wheelbase_m;
    dd->ticks_per_rev = (ticks_per_rev > 0) ? ticks_per_rev : 1;
    diff_drive_reset_odometry(dd);
}

void diff_drive_reset_odometry(diff_drive_t *dd) {
    if (!dd) return;
    dd->x_m = 0.0f;
    dd->y_m = 0.0f;
    dd->theta_rad = 0.0f;
    dd->v_linear_mps = 0.0f;
    dd->omega_radps = 0.0f;
    dd->left_rpm = 0.0f;
    dd->right_rpm = 0.0f;
}

void diff_drive_update_from_ticks(diff_drive_t *dd, int32_t delta_left_ticks, int32_t delta_right_ticks, float dt_s) {
    if (!dd || dt_s <= 1e-6f || dd->ticks_per_rev <= 0) return;

    const float circ = (float)M_PI * dd->wheel_diameter_m;
    const float rev_l = (float)delta_left_ticks / (float)dd->ticks_per_rev;
    const float rev_r = (float)delta_right_ticks / (float)dd->ticks_per_rev;

    const float dist_l = rev_l * circ;
    const float dist_r = rev_r * circ;

    const float d_center = 0.5f * (dist_l + dist_r);
    const float d_theta = (dist_r - dist_l) / dd->wheelbase_m;

    /* Midpoint Runge-Kutta (RK2) integration for accurate curved paths */
    const float mid_theta = dd->theta_rad + 0.5f * d_theta;
    dd->x_m += d_center * cosf(mid_theta);
    dd->y_m += d_center * sinf(mid_theta);
    dd->theta_rad = diff_drive_wrap_angle(dd->theta_rad + d_theta);

    dd->v_linear_mps = d_center / dt_s;
    dd->omega_radps = d_theta / dt_s;
    dd->left_rpm = (rev_l / dt_s) * 60.0f;
    dd->right_rpm = (rev_r / dt_s) * 60.0f;
}

void diff_drive_twist_to_rpm(const diff_drive_t *dd, float v_linear_mps, float omega_radps,
                             float *out_left_rpm, float *out_right_rpm) {
    if (!dd || !out_left_rpm || !out_right_rpm) return;
    const float circ = (float)M_PI * dd->wheel_diameter_m;
    const float half_b = 0.5f * dd->wheelbase_m;

    const float v_l = v_linear_mps - omega_radps * half_b;
    const float v_r = v_linear_mps + omega_radps * half_b;

    *out_left_rpm = (v_l / circ) * 60.0f;
    *out_right_rpm = (v_r / circ) * 60.0f;
}
