#pragma once

#include "ina228_math.hpp"
#include "driver/i2c_master.h"
#include "esp_err.h"

#include <cstdint>

namespace wattmeter::drivers {

class Ina228Driver {
public:
    static constexpr uint8_t kRegConfig = 0x00;
    static constexpr uint8_t kRegAdcConfig = 0x01;
    static constexpr uint8_t kRegVshunt = 0x04;
    static constexpr uint8_t kRegVbus = 0x05;
    static constexpr uint8_t kRegDieTemp = 0x06;
    static constexpr uint8_t kRegMfgId = 0x3E;

    esp_err_t init(i2c_master_bus_handle_t bus, uint8_t addr = 0x40) {
        i2c_device_config_t cfg{};
        cfg.dev_addr_length = I2C_ADDR_BIT_LEN_7;
        cfg.device_address = addr;
        cfg.scl_speed_hz = 400000;
        ESP_ERROR_CHECK(i2c_master_bus_add_device(bus, &cfg, &dev_));

        // Reset + ADCRANGE=0 (+/-163.84mV -> +/-16.384A @ 10mOhm)
        ESP_ERROR_CHECK(write_u16(kRegConfig, 0x0000));
        // Continuous bus + shunt + temp, 1052us conversion, AVG=4 (~120Hz effective update)
        ESP_ERROR_CHECK(write_u16(kRegAdcConfig, 0xFB69));
        return ESP_OK;
    }

    esp_err_t read_sample(Ina228Sample& out, uint32_t shunt_uohm = 10000) {
        uint32_t raw_vbus = 0, raw_vshunt = 0;
        uint16_t raw_temp = 0;
        ESP_ERROR_CHECK(read_u24(kRegVbus, raw_vbus));
        ESP_ERROR_CHECK(read_u24(kRegVshunt, raw_vshunt));
        ESP_ERROR_CHECK(read_u16(kRegDieTemp, raw_temp));
        out = decode_ina228_registers(raw_vbus, raw_vshunt, raw_temp, shunt_uohm, AdcRange::RANGE_163_84MV);
        return ESP_OK;
    }

private:
    i2c_master_dev_handle_t dev_ = nullptr;

    esp_err_t write_u16(uint8_t reg, uint16_t val) {
        uint8_t buf[3] = {reg, static_cast<uint8_t>(val >> 8), static_cast<uint8_t>(val & 0xFF)};
        return i2c_master_transmit(dev_, buf, sizeof(buf), 20);
    }

    esp_err_t read_u16(uint8_t reg, uint16_t& val) {
        uint8_t rx[2]{};
        esp_err_t err = i2c_master_transmit_receive(dev_, &reg, 1, rx, sizeof(rx), 20);
        if (err == ESP_OK) {
            val = (static_cast<uint16_t>(rx[0]) << 8) | rx[1];
        }
        return err;
    }

    esp_err_t read_u24(uint8_t reg, uint32_t& val) {
        uint8_t rx[3]{};
        esp_err_t err = i2c_master_transmit_receive(dev_, &reg, 1, rx, sizeof(rx), 20);
        if (err == ESP_OK) {
            val = (static_cast<uint32_t>(rx[0]) << 16) | (static_cast<uint32_t>(rx[1]) << 8) | rx[2];
        }
        return err;
    }
};

}  // namespace wattmeter::drivers
