#pragma once
#include "esp_err.h"

/* read() re-initialises the chip on its own after an error or a hot-plug. */
esp_err_t bme280_read(float *t_c, float *rh, float *hpa);
