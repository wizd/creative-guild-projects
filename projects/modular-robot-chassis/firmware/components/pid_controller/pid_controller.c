#include "pid_controller.h"

static inline float clampf(float v, float lo, float hi) {
    if (v < lo) return lo;
    if (v > hi) return hi;
    return v;
}

void pid_init(pid_ctrl_t *pid, float kp, float ki, float kd, float out_min, float out_max) {
    if (!pid) return;
    pid->kp = kp;
    pid->ki = ki;
    pid->kd = kd;
    pid->kf = 0.0f;
    pid->out_min = out_min;
    pid->out_max = out_max;
    pid->integral_min = out_min * 0.8f;
    pid->integral_max = out_max * 0.8f;
    pid->d_alpha = 0.35f;
    pid_reset(pid);
}

void pid_set_gains(pid_ctrl_t *pid, float kp, float ki, float kd) {
    if (!pid) return;
    pid->kp = kp;
    pid->ki = ki;
    pid->kd = kd;
}

void pid_set_feedforward(pid_ctrl_t *pid, float kf) {
    if (!pid) return;
    pid->kf = kf;
}

void pid_reset(pid_ctrl_t *pid) {
    if (!pid) return;
    pid->integral = 0.0f;
    pid->prev_measurement = 0.0f;
    pid->prev_d_term = 0.0f;
    pid->initialized = false;
}

float pid_compute(pid_ctrl_t *pid, float setpoint, float measurement, float dt_s) {
    if (!pid || dt_s <= 1e-6f) {
        return 0.0f;
    }

    const float error = setpoint - measurement;
    const float p_term = pid->kp * error;
    const float ff_term = pid->kf * setpoint;

    /* Derivative on measurement with first-order low-pass filter */
    float d_term = 0.0f;
    if (pid->initialized) {
        const float raw_d = -pid->kd * (measurement - pid->prev_measurement) / dt_s;
        d_term = pid->d_alpha * raw_d + (1.0f - pid->d_alpha) * pid->prev_d_term;
    } else {
        pid->initialized = true;
    }
    pid->prev_measurement = measurement;
    pid->prev_d_term = d_term;

    /* Conditional integration (back-calculation style anti-windup) */
    const float candidate_i = clampf(
        pid->integral + pid->ki * error * dt_s,
        pid->integral_min,
        pid->integral_max
    );
    const float raw_out = ff_term + p_term + candidate_i + d_term;

    if ((raw_out >= pid->out_max && error > 0.0f) ||
        (raw_out <= pid->out_min && error < 0.0f)) {
        /* Saturated in same direction as error: freeze integrator */
    } else {
        pid->integral = candidate_i;
    }

    return clampf(ff_term + p_term + pid->integral + d_term, pid->out_min, pid->out_max);
}
