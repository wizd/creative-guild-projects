#include "bh1750.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "i2c_bus.h"

#define ADDR 0x23 /* ADDR tied to GND */
#define CMD_POWER_ON 0x01
#define CMD_ONE_TIME_H 0x20 /* 1 lx resolution, powers down afterwards */

static i2c_master_dev_handle_t dev;

static esp_err_t cmd(uint8_t c) { return i2c_master_transmit(dev, &c, 1, I2C_TIMEOUT_MS); }

esp_err_t bh1750_read(float *lux)
{
    esp_err_t e;
    if (!dev && (e = i2c_bus_add(ADDR, &dev)) != ESP_OK) return e;
    if ((e = cmd(CMD_POWER_ON)) != ESP_OK) return e;
    if ((e = cmd(CMD_ONE_TIME_H)) != ESP_OK) return e;
    vTaskDelay(pdMS_TO_TICKS(185)); /* conversion takes up to 180 ms */
    uint8_t d[2];
    if ((e = i2c_master_receive(dev, d, 2, I2C_TIMEOUT_MS)) != ESP_OK) return e;
    *lux = (float)(d[0] << 8 | d[1]) / 1.2f;
    return ESP_OK;
}
