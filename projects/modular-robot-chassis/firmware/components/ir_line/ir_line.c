#include "ir_line.h"
#include <math.h>

static const float SENSOR_WEIGHTS[5] = {-2.0f, -1.0f, 0.0f, +1.0f, +2.0f};

ir_sensor_frame_t ir_decode_pcf8574_byte(uint8_t raw_byte, bool line_active_low, bool obs_active_low) {
    ir_sensor_frame_t f = {0};
    uint8_t line_raw = raw_byte & 0x1FU;
    f.line_bits = line_active_low ? (uint8_t)((~line_raw) & 0x1FU) : line_raw;

    const bool raw_obs_l = (raw_byte & (1U << 5)) != 0;
    const bool raw_obs_r = (raw_byte & (1U << 6)) != 0;
    f.obs_left  = obs_active_low ? !raw_obs_l : raw_obs_l;
    f.obs_right = obs_active_low ? !raw_obs_r : raw_obs_r;

    /* Mode button is pulled up with switch to GND -> active LOW */
    f.mode_btn_pressed = (raw_byte & (1U << 7)) == 0;
    return f;
}

bool ir_compute_line_error(uint8_t line_bits, float *out_error) {
    float weighted_sum = 0.0f;
    int active_count = 0;

    for (int i = 0; i < 5; ++i) {
        if ((line_bits & (1U << i)) != 0) {
            weighted_sum += SENSOR_WEIGHTS[i];
            active_count++;
        }
    }
    if (active_count == 0) {
        if (out_error) *out_error = 0.0f;
        return false;
    }
    if (out_error) {
        *out_error = weighted_sum / (float)active_count;
    }
    return true;
}

void line_follower_init(line_follower_t *lf, float base_speed_mps) {
    if (!lf) return;
    lf->base_speed_mps = (base_speed_mps > 0.05f) ? base_speed_mps : 0.22f;
    lf->max_omega_radps = 2.6f;
    lf->recovery_omega_radps = 1.6f;
    lf->lost_timeout_s = 1.5f;
    pid_init(&lf->steer_pid, 1.35f, 0.05f, 0.12f, -lf->max_omega_radps, lf->max_omega_radps);
    line_follower_reset(lf);
}

void line_follower_reset(line_follower_t *lf) {
    if (!lf) return;
    pid_reset(&lf->steer_pid);
    lf->last_valid_error = 0.0f;
    lf->lost_timer_s = 0.0f;
    lf->line_lost = false;
}

line_follow_cmd_t line_follower_step(line_follower_t *lf, uint8_t line_bits, float sonar_cm, float dt_s) {
    line_follow_cmd_t cmd = {0.0f, 0.0f, 0.0f, false};
    if (!lf || dt_s <= 0.0f) return cmd;

    /* Safety pause if an obstacle blocks the track directly ahead */
    if (sonar_cm < 15.0f) {
        cmd.v_linear_mps = 0.0f;
        cmd.omega_radps = 0.0f;
        cmd.error = lf->last_valid_error;
        cmd.line_detected = (line_bits & 0x1FU) != 0;
        return cmd;
    }

    float err = 0.0f;
    if (ir_compute_line_error(line_bits, &err)) {
        lf->last_valid_error = err;
        lf->lost_timer_s = 0.0f;
        lf->line_lost = false;

        /* Setpoint = 0, measurement = err -> when line is left (err < 0), pid output > 0 (turn CCW left) */
        const float omega = pid_compute(&lf->steer_pid, 0.0f, err, dt_s);
        /* Slow down proportionally on tight curves */
        const float speed_scale = 1.0f - 0.25f * fabsf(err);
        cmd.v_linear_mps = lf->base_speed_mps * (speed_scale < 0.45f ? 0.45f : speed_scale);
        cmd.omega_radps = omega;
        cmd.error = err;
        cmd.line_detected = true;
    } else {
        lf->lost_timer_s += dt_s;
        lf->line_lost = true;
        cmd.error = lf->last_valid_error;
        cmd.line_detected = false;

        if (lf->lost_timer_s < lf->lost_timeout_s) {
            /* Spin slowly toward the side where the line was last observed */
            cmd.v_linear_mps = 0.05f;
            cmd.omega_radps = (lf->last_valid_error <= 0.0f) ? lf->recovery_omega_radps : -lf->recovery_omega_radps;
        } else {
            /* Give up safely after timeout */
            cmd.v_linear_mps = 0.0f;
            cmd.omega_radps = 0.0f;
        }
    }
    return cmd;
}
