#include "motor_driver.h"
#include <math.h>

static inline float clampf(float v, float lo, float hi) {
    if (v < lo) return lo;
    if (v > hi) return hi;
    return v;
}

motor_pwm_cmd_t motor_compute_pwm(motor_driver_type_t type, float norm_cmd,
                                  uint16_t max_duty, bool brake_on_zero) {
    motor_pwm_cmd_t out = {0, 0, 0};
    norm_cmd = clampf(norm_cmd, -1.0f, 1.0f);
    const float mag = fabsf(norm_cmd);

    if (mag < 1e-4f) {
        if (type == MOTOR_DRIVER_DRV8833 && brake_on_zero) {
            out.in1_duty = max_duty;
            out.in2_duty = max_duty;
        } else {
            out.in1_duty = 0;
            out.in2_duty = 0;
        }
        out.en_duty = 0;
        return out;
    }

    const uint16_t duty = (uint16_t)lroundf(mag * (float)max_duty);

    if (type == MOTOR_DRIVER_DRV8833) {
        /* Slow-decay (active braking between pulses) for linear torque & low-RPM PID */
        const uint16_t inv = (uint16_t)(max_duty - duty);
        if (norm_cmd > 0.0f) {
            out.in1_duty = max_duty;
            out.in2_duty = inv;
        } else {
            out.in1_duty = inv;
            out.in2_duty = max_duty;
        }
        out.en_duty = max_duty;
    } else {
        /* L298N: IN1/IN2 logic direction, ENA/ENB PWM */
        if (norm_cmd > 0.0f) {
            out.in1_duty = 1;
            out.in2_duty = 0;
        } else {
            out.in1_duty = 0;
            out.in2_duty = 1;
        }
        out.en_duty = duty;
    }
    return out;
}
