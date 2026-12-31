/**
 * @file pid_controller.h
 * @brief Discrete-time PID controller with anti-windup, derivative filtering,
 *        and optional feedforward for R150 motor velocity and steering control.
 */
#ifndef R150_PID_CONTROLLER_H
#define R150_PID_CONTROLLER_H

#include <stdbool.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    float kp;
    float ki;
    float kd;
    float kf;              /* Optional feedforward gain */
    float out_min;
    float out_max;
    float integral_min;
    float integral_max;
    float d_alpha;         /* Low-pass filter coefficient [0..1] on derivative */

    /* Internal state */
    float integral;
    float prev_measurement;
    float prev_d_term;
    bool initialized;
} pid_ctrl_t;

void pid_init(pid_ctrl_t *pid, float kp, float ki, float kd, float out_min, float out_max);
void pid_set_gains(pid_ctrl_t *pid, float kp, float ki, float kd);
void pid_set_feedforward(pid_ctrl_t *pid, float kf);
void pid_reset(pid_ctrl_t *pid);

/**
 * @brief Compute next PID control output.
 * Uses derivative-on-measurement to prevent derivative kick on setpoint steps.
 */
float pid_compute(pid_ctrl_t *pid, float setpoint, float measurement, float dt_s);

#ifdef __cplusplus
}
#endif

#endif /* R150_PID_CONTROLLER_H */
