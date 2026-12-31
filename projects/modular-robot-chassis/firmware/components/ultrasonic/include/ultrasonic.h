/**
 * @file ultrasonic.h
 * @brief HC-SR04 ultrasonic ranger, 5-sample median filter, and obstacle-avoidance FSM.
 */
#ifndef R150_ULTRASONIC_H
#define R150_ULTRASONIC_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define SONAR_FILTER_SIZE   5
#define SONAR_MAX_CM        400.0f
#define SONAR_MIN_CM        2.0f

typedef struct {
    float buf[SONAR_FILTER_SIZE];
    uint8_t idx;
    uint8_t count;
    float filtered_cm;
} sonar_filter_t;

typedef enum {
    AVOID_STATE_CLEAR = 0,
    AVOID_STATE_SLOW_DOWN,
    AVOID_STATE_BACKING_UP,
    AVOID_STATE_TURNING
} avoid_state_t;

typedef struct {
    float cruise_speed_mps;
    float slow_dist_cm;
    float stop_dist_cm;
    float backup_time_s;
    float turn_time_s;
    float turn_omega_radps;

    avoid_state_t state;
    float state_timer_s;
    int8_t turn_dir;          /* +1 = CCW left, -1 = CW right */
    int8_t alt_dir;           /* Alternates when obstacle is dead-center */
} avoid_fsm_t;

typedef struct {
    float v_linear_mps;
    float omega_radps;
    avoid_state_t state;
} avoid_cmd_t;

/* Pure-C signal processing & FSM */
float sonar_echo_us_to_cm(uint32_t echo_us);
void sonar_filter_init(sonar_filter_t *f);
float sonar_filter_push(sonar_filter_t *f, float sample_cm);

void avoid_fsm_init(avoid_fsm_t *fsm, float cruise_speed_mps);
void avoid_fsm_reset(avoid_fsm_t *fsm);
avoid_cmd_t avoid_fsm_step(avoid_fsm_t *fsm, float sonar_cm, bool obs_left, bool obs_right, float dt_s);

/* ESP-IDF HC-SR04 hardware driver */
int ultrasonic_hw_init(int pin_trig, int pin_echo);
float ultrasonic_hw_measure_cm(void);

#ifdef __cplusplus
}
#endif

#endif /* R150_ULTRASONIC_H */
