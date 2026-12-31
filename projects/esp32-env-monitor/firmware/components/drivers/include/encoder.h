#pragma once
#include <stdbool.h>
#include "esp_err.h"

esp_err_t encoder_init(int pin_a, int pin_b, int pin_sw);
int encoder_delta(void);  /* quadrature counts since the last call */
bool encoder_pressed(void);
