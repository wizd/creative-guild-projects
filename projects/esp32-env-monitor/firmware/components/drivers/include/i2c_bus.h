#pragma once
#include "driver/i2c_master.h"

/* One shared 400 kHz bus. i2c_master serialises callers internally, so tasks may share it. */
esp_err_t i2c_bus_init(int sda, int scl);
esp_err_t i2c_bus_add(uint8_t addr, i2c_master_dev_handle_t *dev);
esp_err_t i2c_bus_recover(void);
#define I2C_TIMEOUT_MS 50
