#include "pid_heater.h"
#include "cleantimer_types.h"
#include <math.h>
#include <stddef.h>

static float clampf(float v, float lo, float hi) {
    if (v < lo) return lo;
    if (v > hi) return hi;
    return v;
}

void ct_pid_init(ct_pid_heater_t *pid, float kp, float ki, float kd, uint32_t window_ms) {
    if (pid == NULL) return;
    pid->kp = kp;
    pid->ki = ki;
    pid->kd = kd;
    pid->window_ms = (window_ms >= 1000u) ? window_ms : 10000u;
    pid->min_on_ms = 500u;
    ct_pid_reset(pid);
}

void ct_pid_reset(ct_pid_heater_t *pid) {
    if (pid == NULL) return;
    pid->integral = 0.0f;
    pid->prev_measurement = 0.0f;
    pid->initialized = false;
    pid->window_elapsed_ms = 0u;
    pid->last_duty_pct = 0.0f;
}

float ct_pid_update(ct_pid_heater_t *pid, float setpoint_c, float measurement_c, uint32_t dt_ms) {
    if (pid == NULL || dt_ms == 0u || !isfinite(setpoint_c) || !isfinite(measurement_c)) {
        return 0.0f;
    }

    /* Hard thermal pre-cutoff ceiling before 60C interlock trips */
    if (measurement_c >= (CT_TEMP_MAX_SETPOINT_C + 0.5f)) {
        pid->integral = 0.0f;
        pid->last_duty_pct = 0.0f;
        return 0.0f;
    }

    float dt_s = (float)dt_ms / 1000.0f;
    float safe_sp = clampf(setpoint_c, 10.0f, CT_TEMP_MAX_SETPOINT_C);
    float error = safe_sp - measurement_c;

    float p_term = pid->kp * error;

    /* Derivative-on-measurement avoids derivative kick on setpoint change */
    float d_term = 0.0f;
    if (pid->initialized) {
        float d_meas = (measurement_c - pid->prev_measurement) / dt_s;
        d_term = -pid->kd * d_meas;
    }
    pid->prev_measurement = measurement_c;
    pid->initialized = true;

    /* Conditional integration (clamped anti-windup) */
    float provisional = p_term + pid->integral + d_term;
    bool saturated_high = (provisional >= 100.0f) && (error > 0.0f);
    bool saturated_low = (provisional <= 0.0f) && (error < 0.0f);
    if (!saturated_high && !saturated_low) {
        pid->integral = clampf(pid->integral + pid->ki * error * dt_s, 0.0f, 100.0f);
    }

    float output = clampf(p_term + pid->integral + d_term, 0.0f, 100.0f);
    pid->last_duty_pct = output;
    return output;
}

bool ct_pid_ssr_output(ct_pid_heater_t *pid, float duty_pct, uint32_t dt_ms) {
    if (pid == NULL || duty_pct <= 0.0f) {
        return false;
    }
    pid->window_elapsed_ms = (pid->window_elapsed_ms + dt_ms) % pid->window_ms;
    uint32_t on_time_ms = (uint32_t)((clampf(duty_pct, 0.0f, 100.0f) / 100.0f) * (float)pid->window_ms);
    if (on_time_ms < pid->min_on_ms) {
        return false;
    }
    return pid->window_elapsed_ms < on_time_ms;
}
