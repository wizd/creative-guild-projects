#ifndef SERVO_GATE_H
#define SERVO_GATE_H

#include "esp_err.h"
#include "feeder_types.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Pure calculation helpers (host-testable) */
uint32_t servo_gate_angle_to_us(uint16_t angle_deg);
uint32_t servo_gate_us_to_duty(uint32_t pulse_us, uint8_t duty_bits);
uint16_t servo_gate_calc_hold_ms(uint8_t portions, uint16_t portion_ms);

esp_err_t servo_gate_init(int gpio_num, const feeder_settings_t *cfg);
esp_err_t servo_gate_apply_settings(const feeder_settings_t *cfg);
esp_err_t servo_gate_set_angle(uint16_t angle_deg, bool detach_after);
esp_err_t servo_gate_dispense(uint8_t portions, uint16_t *out_open_ms);
void      servo_gate_get_status(servo_status_t *out);

#ifdef __cplusplus
}
#endif

#endif /* SERVO_GATE_H */
