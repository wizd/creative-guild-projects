#include "icm42688.hpp"
#include "pinout.hpp"

#include <cstring>
#include "driver/spi_master.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

namespace pipo {

namespace {
constexpr const char* kTag = "icm42688";
constexpr uint8_t kRegDeviceConfig = 0x11;
constexpr uint8_t kRegTempData1    = 0x1D;
constexpr uint8_t kRegPwrMgmt0     = 0x4E;
constexpr uint8_t kRegGyroConfig0  = 0x4F;
constexpr uint8_t kRegAccelConfig0 = 0x50;
constexpr uint8_t kRegWhoAmI       = 0x75;
constexpr uint8_t kExpectedWhoAmI  = 0x47;

// Full-scale sensitivity: ±8g (4096 LSB/g), ±1000 dps (32.8 LSB/dps)
constexpr float kAccelScaleG    = 1.0f / 4096.0f;
constexpr float kGyroScaleRadS  = (1.0f / 32.8f) * 0.01745329252f;
}  // namespace

bool Icm42688Driver::init() {
    spi_bus_config_t buscfg{};
    buscfg.mosi_io_num = pins::kImuMosi;
    buscfg.miso_io_num = pins::kImuMiso;
    buscfg.sclk_io_num = pins::kImuSck;
    buscfg.quadwp_io_num = -1;
    buscfg.quadhd_io_num = -1;
    if (spi_bus_initialize(SPI2_HOST, &buscfg, SPI_DMA_CH_AUTO) != ESP_OK) {
        ESP_LOGE(kTag, "SPI2 bus init failed");
        return false;
    }

    spi_device_interface_config_t devcfg{};
    devcfg.clock_speed_hz = 12 * 1000 * 1000;  // 12 MHz clean SPI
    devcfg.mode = 0;
    devcfg.spics_io_num = pins::kImuCs;
    devcfg.queue_size = 4;

    spi_device_handle_t handle = nullptr;
    if (spi_bus_add_device(SPI2_HOST, &devcfg, &handle) != ESP_OK) {
        ESP_LOGE(kTag, "SPI2 add device failed");
        return false;
    }
    spi_handle_ = handle;

    // Soft reset
    writeReg(kRegDeviceConfig, 0x01);
    vTaskDelay(pdMS_TO_TICKS(10));

    uint8_t who = 0;
    if (!readRegs(kRegWhoAmI, &who, 1) || who != kExpectedWhoAmI) {
        ESP_LOGE(kTag, "Unexpected WHO_AM_I=0x%02X (expected 0x%02X)", who, kExpectedWhoAmI);
        return false;
    }

    // Enable Gyro + Accel in Low-Noise mode
    writeReg(kRegPwrMgmt0, 0x0F);
    vTaskDelay(pdMS_TO_TICKS(5));
    // Gyro: ±1000 dps (0x01 << 5) | 200 Hz ODR (0x07) -> 0x27
    writeReg(kRegGyroConfig0, 0x27);
    // Accel: ±8g (0x01 << 5) | 200 Hz ODR (0x07) -> 0x27
    writeReg(kRegAccelConfig0, 0x27);

    ESP_LOGI(kTag, "ICM-42688-P initialized at 200 Hz (±8g, ±1000dps)");
    return true;
}

bool Icm42688Driver::writeReg(uint8_t reg, uint8_t val) {
    uint8_t tx[2] = {static_cast<uint8_t>(reg & 0x7Fu), val};
    spi_transaction_t t{};
    t.length = 16;
    t.tx_buffer = tx;
    return spi_device_polling_transmit(static_cast<spi_device_handle_t>(spi_handle_), &t) == ESP_OK;
}

bool Icm42688Driver::readRegs(uint8_t reg, uint8_t* buf, int len) {
    uint8_t tx[16]{};
    uint8_t rx[16]{};
    if (len + 1 > static_cast<int>(sizeof(tx))) return false;
    tx[0] = static_cast<uint8_t>(reg | 0x80u);
    spi_transaction_t t{};
    t.length = static_cast<size_t>((len + 1) * 8);
    t.tx_buffer = tx;
    t.rx_buffer = rx;
    if (spi_device_polling_transmit(static_cast<spi_device_handle_t>(spi_handle_), &t) != ESP_OK) {
        return false;
    }
    std::memcpy(buf, rx + 1, static_cast<size_t>(len));
    return true;
}

bool Icm42688Driver::readSample(ImuSample& out) {
    uint8_t raw[14]{};
    if (!readRegs(kRegTempData1, raw, sizeof(raw))) {
        return false;
    }
    auto i16 = [&](int idx) -> int16_t {
        return static_cast<int16_t>((static_cast<uint16_t>(raw[idx]) << 8) | raw[idx + 1]);
    };
    out.temp_c = static_cast<float>(i16(0)) / 132.48f + 25.0f;
    out.accel_g = {
        static_cast<float>(i16(2)) * kAccelScaleG,
        static_cast<float>(i16(4)) * kAccelScaleG,
        static_cast<float>(i16(6)) * kAccelScaleG,
    };
    out.gyro_rads = {
        static_cast<float>(i16(8)) * kGyroScaleRadS - gyro_bias_.x,
        static_cast<float>(i16(10)) * kGyroScaleRadS - gyro_bias_.y,
        static_cast<float>(i16(12)) * kGyroScaleRadS - gyro_bias_.z,
    };
    return true;
}

void Icm42688Driver::calibrateGyroBias(int samples) {
    Vec3 sum{};
    int ok = 0;
    gyro_bias_ = {};
    for (int i = 0; i < samples; ++i) {
        ImuSample s{};
        if (readSample(s)) {
            sum.x += s.gyro_rads.x;
            sum.y += s.gyro_rads.y;
            sum.z += s.gyro_rads.z;
            ++ok;
        }
        vTaskDelay(pdMS_TO_TICKS(5));
    }
    if (ok > 0) {
        gyro_bias_ = {sum.x / ok, sum.y / ok, sum.z / ok};
    }
}

}  // namespace pipo
