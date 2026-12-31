#include "ultrasonic.h"
#include <string.h>

float sonar_echo_us_to_cm(uint32_t echo_us) {
    /* Speed of sound ~343 m/s => round-trip 58.31 us/cm */
    if (echo_us < 100 || echo_us > 25000) {
        return SONAR_MAX_CM;
    }
    const float cm = (float)echo_us * 0.01715f;
    if (cm < SONAR_MIN_CM) return SONAR_MIN_CM;
    if (cm > SONAR_MAX_CM) return SONAR_MAX_CM;
    return cm;
}

void sonar_filter_init(sonar_filter_t *f) {
    if (!f) return;
    memset(f, 0, sizeof(*f));
    f->filtered_cm = SONAR_MAX_CM;
}

float sonar_filter_push(sonar_filter_t *f, float sample_cm) {
    if (!f) return sample_cm;
    if (sample_cm < SONAR_MIN_CM) sample_cm = SONAR_MIN_CM;
    if (sample_cm > SONAR_MAX_CM) sample_cm = SONAR_MAX_CM;

    f->buf[f->idx] = sample_cm;
    f->idx = (uint8_t)((f->idx + 1U) % SONAR_FILTER_SIZE);
    if (f->count < SONAR_FILTER_SIZE) {
        f->count++;
    }

    float sorted[SONAR_FILTER_SIZE];
    for (uint8_t i = 0; i < f->count; ++i) {
        sorted[i] = f->buf[i];
    }
    /* Insertion sort on <=5 elements */
    for (uint8_t i = 1; i < f->count; ++i) {
        float key = sorted[i];
        int j = (int)i - 1;
        while (j >= 0 && sorted[j] > key) {
            sorted[j + 1] = sorted[j];
            j--;
        }
        sorted[j + 1] = key;
    }
    f->filtered_cm = sorted[f->count / 2U];
    return f->filtered_cm;
}

void avoid_fsm_init(avoid_fsm_t *fsm, float cruise_speed_mps) {
    if (!fsm) return;
    fsm->cruise_speed_mps = (cruise_speed_mps > 0.05f) ? cruise_speed_mps : 0.25f;
    fsm->slow_dist_cm = 38.0f;
    fsm->stop_dist_cm = 22.0f;
    fsm->backup_time_s = 0.35f;
    fsm->turn_time_s = 0.55f;
    fsm->turn_omega_radps = 2.0f;
    fsm->alt_dir = 1;
    avoid_fsm_reset(fsm);
}

void avoid_fsm_reset(avoid_fsm_t *fsm) {
    if (!fsm) return;
    fsm->state = AVOID_STATE_CLEAR;
    fsm->state_timer_s = 0.0f;
    fsm->turn_dir = 1;
}

static int8_t choose_turn_dir(avoid_fsm_t *fsm, bool obs_left, bool obs_right) {
    if (obs_left && !obs_right)  return -1; /* Obstacle on left -> turn right (CW) */
    if (obs_right && !obs_left)  return +1; /* Obstacle on right -> turn left (CCW) */
    /* Both or neither triggered -> alternate to avoid getting trapped in corners */
    fsm->alt_dir = (int8_t)(-fsm->alt_dir);
    return fsm->alt_dir;
}

avoid_cmd_t avoid_fsm_step(avoid_fsm_t *fsm, float sonar_cm, bool obs_left, bool obs_right, float dt_s) {
    avoid_cmd_t cmd = {0.0f, 0.0f, AVOID_STATE_CLEAR};
    if (!fsm || dt_s <= 0.0f) return cmd;

    const bool front_blocked = (sonar_cm < fsm->stop_dist_cm) || (obs_left && obs_right);

    switch (fsm->state) {
        case AVOID_STATE_CLEAR:
            if (front_blocked) {
                fsm->turn_dir = choose_turn_dir(fsm, obs_left, obs_right);
                fsm->state = AVOID_STATE_BACKING_UP;
                fsm->state_timer_s = fsm->backup_time_s;
            } else if (sonar_cm < fsm->slow_dist_cm || obs_left || obs_right) {
                fsm->state = AVOID_STATE_SLOW_DOWN;
            }
            break;

        case AVOID_STATE_SLOW_DOWN:
            if (front_blocked) {
                fsm->turn_dir = choose_turn_dir(fsm, obs_left, obs_right);
                fsm->state = AVOID_STATE_BACKING_UP;
                fsm->state_timer_s = fsm->backup_time_s;
            } else if (sonar_cm >= (fsm->slow_dist_cm + 5.0f) && !obs_left && !obs_right) {
                fsm->state = AVOID_STATE_CLEAR;
            }
            break;

        case AVOID_STATE_BACKING_UP:
            fsm->state_timer_s -= dt_s;
            if (fsm->state_timer_s <= 0.0f) {
                fsm->state = AVOID_STATE_TURNING;
                fsm->state_timer_s = fsm->turn_time_s;
            }
            break;

        case AVOID_STATE_TURNING:
            fsm->state_timer_s -= dt_s;
            if (fsm->state_timer_s <= 0.0f) {
                if (sonar_cm < fsm->stop_dist_cm) {
                    /* Still blocked: extend turn in same direction */
                    fsm->state_timer_s = fsm->turn_time_s * 0.6f;
                } else {
                    fsm->state = AVOID_STATE_CLEAR;
                }
            }
            break;
    }

    cmd.state = fsm->state;
    switch (fsm->state) {
        case AVOID_STATE_CLEAR:
            cmd.v_linear_mps = fsm->cruise_speed_mps;
            cmd.omega_radps = 0.0f;
            break;
        case AVOID_STATE_SLOW_DOWN:
            cmd.v_linear_mps = fsm->cruise_speed_mps * 0.45f;
            if (obs_left && !obs_right)       cmd.omega_radps = -0.8f;
            else if (obs_right && !obs_left)  cmd.omega_radps = +0.8f;
            else                              cmd.omega_radps = 0.0f;
            break;
        case AVOID_STATE_BACKING_UP:
            cmd.v_linear_mps = -fsm->cruise_speed_mps * 0.55f;
            cmd.omega_radps = 0.0f;
            break;
        case AVOID_STATE_TURNING:
            cmd.v_linear_mps = 0.0f;
            cmd.omega_radps = (float)fsm->turn_dir * fsm->turn_omega_radps;
            break;
    }
    return cmd;
}
