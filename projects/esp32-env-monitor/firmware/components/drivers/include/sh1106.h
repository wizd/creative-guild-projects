#pragma once
#include <stdbool.h>
#include "esp_err.h"
#include "gfx.h"

/* Sends only the 8-pixel rows that changed. Re-initialises the panel after a bus error. */
esp_err_t sh1106_show(const gfx_t *g);
esp_err_t sh1106_power(bool on);
esp_err_t sh1106_contrast(uint8_t level);
