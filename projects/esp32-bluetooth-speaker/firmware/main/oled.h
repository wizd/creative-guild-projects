// SPDX-License-Identifier: MIT
// SSD1306 128x64 on I2C. The display is optional: without one all calls are no-ops.
#pragma once
#include <stdbool.h>

#include "canvas.h"

bool oled_init(void); // false when no display answers at 0x3C or 0x3D
void oled_flush(const canvas_t *c);
void oled_off(void);
