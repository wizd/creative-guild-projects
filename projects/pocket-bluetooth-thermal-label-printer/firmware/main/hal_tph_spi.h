#ifndef LABELSNP_HAL_TPH_SPI_H
#define LABELSNP_HAL_TPH_SPI_H

#include <stdint.h>
#include <stdbool.h>
#include "labelsnp_config.h"
#include "thermal_planner.h"
#include "safety_fsm.h"

void hal_tph_init(void);
void hal_tph_set_vh_enable(bool enable);
void hal_tph_read_sensors(ls_sensor_sample_t *out);
void hal_tph_shift_and_latch(const uint8_t line[LABELSNP_LINE_BYTES]);
void hal_tph_fire_plan(const ls_line_plan_t *plan);
void hal_motor_enable(bool enable);
void hal_motor_step_dots(uint16_t dots);
void hal_led_ring_set_duty(uint8_t duty_pct);
bool hal_button_pressed(void);

#endif /* LABELSNP_HAL_TPH_SPI_H */
