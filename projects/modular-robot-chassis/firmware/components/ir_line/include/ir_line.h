/**
 * @file ir_line.h
 * @brief 5-channel IR line tracker (PCF8574T I2C + GPIO fallback) & steering PID.
 */
#ifndef R150_IR_LINE_H
#define R150_IR_LINE_H

#include <stdbool.h>
#include <stdint.h>
#include "pid_controller.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    uint8_t line_bits;    /* Bits 0..4: far-left .. far-right (1 = on line) */
    bool obs_left;        /* Side IR obstacle L (PCF8574 P5) */
    bool obs_right;       /* Side IR obstacle R (PCF8574 P6) */
    bool mode_btn_pressed;/* Mode button (PCF8574 P7, active LOW) */
} ir_sensor_frame_t;

typedef struct {
    float base_speed_mps;
    float max_omega_radps;
    float recovery_omega_radps;
    float lost_timeout_s;

    pid_ctrl_t steer_pid;
    float last_valid_error;
    float lost_timer_s;
    bool line_lost;
} line_follower_t;

typedef struct {
    float v_linear_mps;
    float omega_radps;
    float error;
    bool line_detected;
} line_follow_cmd_t;

/* Pure-C logic */
ir_sensor_frame_t ir_decode_pcf8574_byte(uint8_t raw_byte, bool line_active_low, bool obs_active_low);

/**
 * @brief Weighted centroid line error in [-2.0, +2.0].
 * Negative = line is to the left (turn left, +omega); Positive = line is to the right (-omega).
 * Returns true if at least one sensor sees the line.
 */
bool ir_compute_line_error(uint8_t line_bits, float *out_error);

void line_follower_init(line_follower_t *lf, float base_speed_mps);
void line_follower_reset(line_follower_t *lf);
line_follow_cmd_t line_follower_step(line_follower_t *lf, uint8_t line_bits, float sonar_cm, float dt_s);

/* ESP-IDF hardware readout via shared I2C0 master bus */
int ir_line_hw_init(void *i2c_bus_handle, uint8_t pcf8574_addr, bool line_active_low);
int ir_line_hw_read(ir_sensor_frame_t *out_frame);

#ifdef __cplusplus
}
#endif

#endif /* R150_IR_LINE_H */
