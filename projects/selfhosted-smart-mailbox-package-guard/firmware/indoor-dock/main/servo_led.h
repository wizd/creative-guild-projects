#ifndef MAILGUARD_SERVO_LED_H
#define MAILGUARD_SERVO_LED_H

#include "mailguard_dock_fsm.h"
#include <stdbool.h>

void mg_servo_led_init(void);
void mg_servo_led_apply(const mg_dock_state_t *st);
bool mg_reset_button_is_pressed(void);

#endif /* MAILGUARD_SERVO_LED_H */
