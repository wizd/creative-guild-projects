#pragma once
#include <stdbool.h>
#include "esp_err.h"
#include "pms_frame.h"

/* tx/rx are named from the ESP32 side. set/reset are active-high enable / active-low reset. */
esp_err_t pms5003_init(int tx, int rx, int set, int reset);
void pms5003_power(bool on);
/* Drains the UART and returns true if at least one valid frame arrived; keeps the newest one. */
bool pms5003_poll(pms_data_t *out);
