#pragma once

#include "driver/i2c_master.h"
#include "esp_err.h"

#include <cstdint>

namespace wattmeter::drivers {

// Auto-detects QMA7981 (0x12) or LIS3DH (0x18) and provides hysteretic 0/180-deg HUD orientation
class ImuOrientationDriver {
public:
    esp_err_t init(i2c_master_bus_handle_t bus, uint8_t qma_addr = 0x12, uint8_t lis_addr = 0x18) {
        if (i2c_master_probe(bus, qma_addr, 20) == ESP_OK) {
            is_qma7981_ = true;
            add_device(bus, qma_addr);
            uint8_t wake[2] = {0x11, 0xC0};  // QMA7981 active mode
            return i2c_master_transmit(dev_, wake, sizeof(wake), 20);
        }
        if (i2c_master_probe(bus, lis_addr, 20) == ESP_OK) {
            is_qma7981_ = false;
            add_device(bus, lis_addr);
            uint8_t ctrl1[2] = {0x20, 0x27};  // LIS3DH 10Hz XYZ normal mode
            return i2c_master_transmit(dev_, ctrl1, sizeof(ctrl1), 20);
        }
        return ESP_ERR_NOT_FOUND;
    }

    // Returns true if screen should be rotated 180 degrees (with +/-0.35g hysteresis)
    bool update_flipped_state() {
        if (!dev_) return flipped_;
        uint8_t reg = is_qma7981_ ? 0x03 : (0x2A | 0x80);  // Y-axis accel
        uint8_t raw[2]{};
        if (i2c_master_transmit_receive(dev_, &reg, 1, raw, sizeof(raw), 10) != ESP_OK) {
            return flipped_;
        }
        const int16_t ay = static_cast<int16_t>((static_cast<uint16_t>(raw[1]) << 8) | raw[0]);
        if (!flipped_ && ay < -5700) {
            flipped_ = true;
        } else if (flipped_ && ay > 5700) {
            flipped_ = false;
        }
        return flipped_;
    }

    bool is_flipped() const { return flipped_; }

private:
    i2c_master_dev_handle_t dev_ = nullptr;
    bool is_qma7981_ = true;
    bool flipped_ = false;

    void add_device(i2c_master_bus_handle_t bus, uint8_t addr) {
        i2c_device_config_t cfg{};
        cfg.dev_addr_length = I2C_ADDR_BIT_LEN_7;
        cfg.device_address = addr;
        cfg.scl_speed_hz = 400000;
        (void)i2c_master_bus_add_device(bus, &cfg, &dev_);
    }
};

}  // namespace wattmeter::drivers
