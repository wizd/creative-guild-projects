#pragma once
#include "esp_err.h"
typedef struct fake_dev *i2c_master_dev_handle_t;
esp_err_t i2c_master_transmit(i2c_master_dev_handle_t d, const uint8_t *w, size_t n, int ms);
esp_err_t i2c_master_receive(i2c_master_dev_handle_t d, uint8_t *r, size_t n, int ms);
esp_err_t i2c_master_transmit_receive(i2c_master_dev_handle_t d, const uint8_t *w, size_t n, uint8_t *r, size_t m, int ms);
