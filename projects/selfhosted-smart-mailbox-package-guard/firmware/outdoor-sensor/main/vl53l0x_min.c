#include "vl53l0x_min.h"
#include "board_pins.h"

#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "mg_vl53l0x";

#define REG_IDENTIFICATION_MODEL_ID  0xC0
#define REG_SYSRANGE_START           0x00
#define REG_RESULT_INTERRUPT_STATUS  0x13
#define REG_RESULT_RANGE_STATUS      0x14
#define REG_SYSTEM_INTERRUPT_CLEAR   0x0B

static esp_err_t reg_write_u8(i2c_master_dev_handle_t dev, uint8_t reg, uint8_t val) {
    uint8_t buf[2] = {reg, val};
    return i2c_master_transmit(dev, buf, sizeof(buf), 50);
}

static esp_err_t reg_read_bytes(i2c_master_dev_handle_t dev, uint8_t reg, uint8_t *out, size_t len) {
    return i2c_master_transmit_receive(dev, &reg, 1, out, len, 50);
}

bool mg_vl53l0x_power_and_sample(uint16_t *samples_out, size_t sample_count) {
    if (!samples_out || sample_count == 0) return false;

    /* Enable P-MOSFET load switch Q1 (active-low) and deassert XSHUT */
    gpio_set_level(MG_PIN_SENS_PWR_EN_N, 0);
    gpio_set_level(MG_PIN_VL53_XSHUT, 1);
    vTaskDelay(pdMS_TO_TICKS(5));

    i2c_master_bus_config_t bus_cfg = {
        .i2c_port = I2C_NUM_0,
        .sda_io_num = MG_PIN_I2C_SDA,
        .scl_io_num = MG_PIN_I2C_SCL,
        .clk_source = I2C_CLK_SRC_DEFAULT,
        .glitch_ignore_cnt = 7,
        .flags.enable_internal_pullup = false,
    };
    i2c_master_bus_handle_t bus = NULL;
    if (i2c_new_master_bus(&bus_cfg, &bus) != ESP_OK) {
        goto fail_power_off;
    }

    i2c_device_config_t dev_cfg = {
        .dev_addr_length = I2C_ADDR_BIT_LEN_7,
        .device_address = MG_VL53L0X_I2C_ADDR,
        .scl_speed_hz = 400000,
    };
    i2c_master_dev_handle_t dev = NULL;
    if (i2c_master_bus_add_device(bus, &dev_cfg, &dev) != ESP_OK) {
        i2c_del_master_bus(bus);
        goto fail_power_off;
    }

    uint8_t model_id = 0;
    if (reg_read_bytes(dev, REG_IDENTIFICATION_MODEL_ID, &model_id, 1) != ESP_OK || model_id != 0xEE) {
        ESP_LOGW(TAG, "VL53L0X probe failed (id=0x%02x)", model_id);
        i2c_master_bus_rm_device(dev);
        i2c_del_master_bus(bus);
        goto fail_power_off;
    }

    size_t ok_cnt = 0;
    for (size_t i = 0; i < sample_count; ++i) {
        samples_out[i] = 8190;
        if (reg_write_u8(dev, REG_SYSRANGE_START, 0x01) != ESP_OK) continue;
        for (int wait = 0; wait < 25; ++wait) {
            uint8_t st = 0;
            if (reg_read_bytes(dev, REG_RESULT_INTERRUPT_STATUS, &st, 1) == ESP_OK && (st & 0x07)) {
                break;
            }
            vTaskDelay(pdMS_TO_TICKS(4));
        }
        uint8_t raw[12] = {0};
        if (reg_read_bytes(dev, REG_RESULT_RANGE_STATUS, raw, sizeof(raw)) == ESP_OK) {
            uint16_t mm = ((uint16_t)raw[10] << 8) | raw[11];
            samples_out[i] = mm;
            ok_cnt++;
        }
        reg_write_u8(dev, REG_SYSTEM_INTERRUPT_CLEAR, 0x01);
    }

    i2c_master_bus_rm_device(dev);
    i2c_del_master_bus(bus);
    /* Cut VL53L0X power completely before returning -> 0 uA standby */
    gpio_set_level(MG_PIN_VL53_XSHUT, 0);
    gpio_set_level(MG_PIN_SENS_PWR_EN_N, 1);
    return ok_cnt > 0;

fail_power_off:
    gpio_set_level(MG_PIN_VL53_XSHUT, 0);
    gpio_set_level(MG_PIN_SENS_PWR_EN_N, 1);
    return false;
}
