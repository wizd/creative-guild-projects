#include "sht40_driver.hpp"
#include "ir_rmt_driver.hpp"

#include "driver/i2c_master.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

namespace irhub {

namespace {
constexpr const char* TAG = "sht40";
constexpr uint8_t kSht40Addr = 0x44;
constexpr uint8_t kCmdMeasureHighPrec = 0xFD;

i2c_master_bus_handle_t g_bus = nullptr;
i2c_master_dev_handle_t g_dev = nullptr;
}  // namespace

esp_err_t Sht40Driver::init() {
    i2c_master_bus_config_t bus_cfg = {};
    bus_cfg.i2c_port = I2C_NUM_0;
    bus_cfg.sda_io_num = kPinI2cSda;
    bus_cfg.scl_io_num = kPinI2cScl;
    bus_cfg.clk_source = I2C_CLK_SRC_DEFAULT;
    bus_cfg.glitch_ignore_cnt = 7;
    bus_cfg.flags.enable_internal_pullup = true;
    ESP_ERROR_CHECK(i2c_new_master_bus(&bus_cfg, &g_bus));

    i2c_device_config_t dev_cfg = {};
    dev_cfg.dev_addr_length = I2C_ADDR_BIT_LEN_7;
    dev_cfg.device_address = kSht40Addr;
    dev_cfg.scl_speed_hz = 100000;
    ESP_ERROR_CHECK(i2c_master_bus_add_device(g_bus, &dev_cfg, &g_dev));

    ESP_LOGI(TAG, "SHT40-AD1B-R2 initialized on I2C 0x%02X (SDA=GPIO%d, SCL=GPIO%d)", kSht40Addr, kPinI2cSda, kPinI2cScl);
    return ESP_OK;
}

Sht40Reading Sht40Driver::read_high_precision() {
    uint8_t cmd = kCmdMeasureHighPrec;
    if (i2c_master_transmit(g_dev, &cmd, 1, 50) != ESP_OK) {
        return {};
    }
    vTaskDelay(pdMS_TO_TICKS(10));  // SHT40 max measurement time = 8.3ms
    uint8_t raw[6] = {};
    if (i2c_master_receive(g_dev, raw, sizeof(raw), 50) != ESP_OK) {
        return {};
    }
    return IrCodec::decode_sht40_bytes(raw);
}

}  // namespace irhub
