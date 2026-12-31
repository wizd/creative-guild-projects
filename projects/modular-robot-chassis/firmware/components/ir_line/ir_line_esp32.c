#include "ir_line.h"
#include <stddef.h>
#include "driver/i2c_master.h"
#include "esp_err.h"
#include "esp_log.h"

static const char *TAG = "ir_line";

static i2c_master_dev_handle_t s_pcf_dev = NULL;
static bool s_line_active_low = false;

int ir_line_hw_init(void *i2c_bus_handle, uint8_t pcf8574_addr, bool line_active_low) {
    if (!i2c_bus_handle) return -1;
    s_line_active_low = line_active_low;

    i2c_device_config_t dev_cfg = {
        .dev_addr_length = I2C_ADDR_BIT_LEN_7,
        .device_address = pcf8574_addr,
        .scl_speed_hz = 400000,
    };
    esp_err_t err = i2c_master_bus_add_device((i2c_master_bus_handle_t)i2c_bus_handle, &dev_cfg, &s_pcf_dev);
    if (err != ESP_OK) {
        ESP_LOGW(TAG, "PCF8574 add device failed (0x%02X): %d", pcf8574_addr, (int)err);
        return -1;
    }

    /* Configure all 8 quasi-bidirectional pins as inputs by writing 0xFF */
    uint8_t all_high = 0xFF;
    err = i2c_master_transmit(s_pcf_dev, &all_high, 1, 20);
    if (err != ESP_OK) {
        ESP_LOGW(TAG, "PCF8574 @ 0x%02X not responding (sensor board disconnected?)", pcf8574_addr);
        return -1;
    }
    ESP_LOGI(TAG, "PCF8574T IR sensor hub ready @ 0x%02X", pcf8574_addr);
    return 0;
}

int ir_line_hw_read(ir_sensor_frame_t *out_frame) {
    if (!out_frame) return -1;
    if (!s_pcf_dev) {
        out_frame->line_bits = 0;
        out_frame->obs_left = false;
        out_frame->obs_right = false;
        out_frame->mode_btn_pressed = false;
        return -1;
    }

    uint8_t raw = 0xFF;
    esp_err_t err = i2c_master_receive(s_pcf_dev, &raw, 1, 15);
    if (err != ESP_OK) {
        return -1;
    }
    /* Side IR obstacle modules (FC-51 / LM393) are active-LOW when object detected */
    *out_frame = ir_decode_pcf8574_byte(raw, s_line_active_low, true);
    return 0;
}
