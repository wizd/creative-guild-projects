#include "bme280.h"
#include "bme280_math.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "i2c_bus.h"

#define ADDR 0x76 /* SDO tied to GND */
#define REG_ID 0xD0
#define REG_CTRL_HUM 0xF2
#define REG_STATUS 0xF3
#define REG_CTRL_MEAS 0xF4
#define REG_CONFIG 0xF5
#define REG_DATA 0xF7

static i2c_master_dev_handle_t dev;
static bme280_cal_t cal;
static bool ready;

static esp_err_t rd(uint8_t reg, uint8_t *buf, size_t n)
{
    return i2c_master_transmit_receive(dev, &reg, 1, buf, n, I2C_TIMEOUT_MS);
}

static esp_err_t wr(uint8_t reg, uint8_t val)
{
    const uint8_t b[2] = {reg, val};
    return i2c_master_transmit(dev, b, 2, I2C_TIMEOUT_MS);
}

static esp_err_t setup(void)
{
    esp_err_t e;
    uint8_t id, tp[26], h[7];
    if (!dev && (e = i2c_bus_add(ADDR, &dev)) != ESP_OK) return e;
    if ((e = rd(REG_ID, &id, 1)) != ESP_OK) return e;
    if (id != 0x60) return ESP_ERR_NOT_FOUND; /* 0x58 would be a BMP280 without humidity */
    if ((e = rd(0x88, tp, sizeof tp)) != ESP_OK) return e;
    if ((e = rd(0xE1, h, sizeof h)) != ESP_OK) return e;
    bme280_parse_cal(&cal, tp, h);
    if ((e = wr(REG_CTRL_HUM, 0x01)) != ESP_OK) return e; /* humidity x1, latched by the next ctrl_meas write */
    if ((e = wr(REG_CONFIG, 0x00)) != ESP_OK) return e;   /* no IIR: samples are 2 s apart */
    ready = true;
    return ESP_OK;
}

esp_err_t bme280_read(float *t_c, float *rh, float *hpa)
{
    esp_err_t e = ready ? ESP_OK : setup();
    if (e != ESP_OK) return e;
    /* Forced mode: T x1, P x4. The chip sleeps between samples, which keeps self-heating low. */
    e = wr(REG_CTRL_MEAS, 1 << 5 | 3 << 2 | 1);
    uint8_t st = 0x08, d[8];
    for (int i = 0; e == ESP_OK && (st & 0x08) && i < 5; i++) {
        vTaskDelay(pdMS_TO_TICKS(15)); /* t_measure,max = 16.2 ms; the loop covers the rest */
        e = rd(REG_STATUS, &st, 1);
    }
    if (e == ESP_OK && (st & 0x08)) e = ESP_ERR_TIMEOUT;
    if (e == ESP_OK) e = rd(REG_DATA, d, sizeof d);
    if (e != ESP_OK) {
        ready = false;
        return e;
    }
    bme280_compensate(&cal, d, t_c, rh, hpa);
    return ESP_OK;
}
