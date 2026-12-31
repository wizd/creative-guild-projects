/**
 * @file motor_driver.h
 * @brief Dual DC motor driver supporting DRV8833 (primary PCB) and L298N.
 */
#ifndef R150_MOTOR_DRIVER_H
#define R150_MOTOR_DRIVER_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    MOTOR_DRIVER_DRV8833 = 0,
    MOTOR_DRIVER_L298N   = 1
} motor_driver_type_t;

typedef enum {
    MOTOR_CH_LEFT  = 0,
    MOTOR_CH_RIGHT = 1
} motor_channel_t;

typedef struct {
    uint16_t in1_duty;     /* DRV8833 PWM duty, or L298N logic level (0/1) */
    uint16_t in2_duty;     /* DRV8833 PWM duty, or L298N logic level (0/1) */
    uint16_t en_duty;      /* L298N ENA/ENB PWM duty (unused for DRV8833) */
} motor_pwm_cmd_t;

typedef struct {
    motor_driver_type_t type;
    int pin_l_in1;
    int pin_l_in2;
    int pin_r_in1;
    int pin_r_in2;
    int pin_nsleep;        /* DRV8833 nSLEEP or L298N ENA */
    int pin_nfault;        /* DRV8833 nFAULT (active LOW) or -1 */
    int pin_l298n_enb;     /* L298N ENB or -1 */
    uint32_t pwm_freq_hz;
    uint16_t max_duty;
    bool invert_left;
    bool invert_right;
} motor_driver_cfg_t;

/**
 * @brief Pure math conversion: normalized duty [-1.0, +1.0] -> H-bridge signals.
 *
 * DRV8833 uses slow-decay (brake) PWM modulation for superior low-speed torque
 * linearity: forward drives IN1=MAX, IN2=MAX*(1-u); reverse drives IN1=MAX*(1-u), IN2=MAX.
 * L298N sets IN1/IN2 direction bits and EN PWM = MAX*|u|.
 */
motor_pwm_cmd_t motor_compute_pwm(motor_driver_type_t type, float norm_cmd,
                                  uint16_t max_duty, bool brake_on_zero);

/* ESP-IDF hardware driver API */
int motor_driver_init(const motor_driver_cfg_t *cfg);
void motor_driver_enable(bool enable);
void motor_driver_set_channel(motor_channel_t ch, float norm_cmd);
void motor_driver_set_dual(float left_norm, float right_norm);
void motor_driver_brake_all(void);
void motor_driver_coast_all(void);
bool motor_driver_is_fault(void);

#ifdef __cplusplus
}
#endif

#endif /* R150_MOTOR_DRIVER_H */
