// SSD1306 128x64 over I2C. The clock keeps working without a display attached.
#pragma once
#include <stdint.h>

void display_init(void);
void display_flush(const uint8_t *framebuffer);
void display_off(void);
