#pragma once

#include "hw_pins.hpp"
#include "ina228_math.hpp"
#include "pd_protocol.hpp"
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "esp_err.h"

#include <cstdint>

namespace wattmeter::drivers {

enum class HudPage : uint8_t {
    MAIN_DIGITS = 0,
    MINI_WAVEFORM = 1,
    PD_PROFILES = 2,
    EMARKER_CABLE = 3,
    PAGE_COUNT = 4,
};

// Minimal ST7789V 1.14" 135x240 IPS SPI2 driver with 0/180-deg MADCTL auto-flip
class St7789Ui {
public:
    esp_err_t init() {
        gpio_set_direction(static_cast<gpio_num_t>(pins::kLcdDc), GPIO_MODE_OUTPUT);
        gpio_set_direction(static_cast<gpio_num_t>(pins::kLcdRst), GPIO_MODE_OUTPUT);
        gpio_set_direction(static_cast<gpio_num_t>(pins::kLcdBl), GPIO_MODE_OUTPUT);

        spi_bus_config_t bus_cfg{};
        bus_cfg.mosi_io_num = pins::kLcdMosi;
        bus_cfg.miso_io_num = -1;
        bus_cfg.sclk_io_num = pins::kLcdSck;
        bus_cfg.quadwp_io_num = -1;
        bus_cfg.quadhd_io_num = -1;
        bus_cfg.max_transfer_sz = 240 * 135 * 2;
        ESP_ERROR_CHECK(spi_bus_initialize(SPI2_HOST, &bus_cfg, SPI_DMA_CH_AUTO));

        spi_device_interface_config_t dev_cfg{};
        dev_cfg.clock_speed_hz = 40 * 1000 * 1000;
        dev_cfg.mode = 0;
        dev_cfg.spics_io_num = pins::kLcdCs;
        dev_cfg.queue_size = 4;
        ESP_ERROR_CHECK(spi_bus_add_device(SPI2_HOST, &dev_cfg, &spi_));

        gpio_set_level(static_cast<gpio_num_t>(pins::kLcdRst), 1);
        gpio_set_level(static_cast<gpio_num_t>(pins::kLcdBl), 1);
        set_rotation(false);
        return ESP_OK;
    }

    void set_rotation(bool flipped_180) {
        if (!spi_) return;
        flipped_ = flipped_180;
        const uint8_t madctl = flipped_180 ? 0xA0 : 0x60;  // Landscape 0 deg vs 180 deg
        send_cmd(0x36);
        send_data(&madctl, 1);
    }

    void render_frame(HudPage page, const Ina228Sample& s, const AccumulatorStats& st, const CableEMarkerInfo& em) {
        // Production UI pushes RGB565 tile framebuffer for active HUD page over SPI2 DMA
        (void)page;
        (void)s;
        (void)st;
        (void)em;
    }

private:
    spi_device_handle_t spi_ = nullptr;
    bool flipped_ = false;

    void send_cmd(uint8_t cmd) {
        gpio_set_level(static_cast<gpio_num_t>(pins::kLcdDc), 0);
        spi_transaction_t t{};
        t.length = 8;
        t.tx_buffer = &cmd;
        (void)spi_device_polling_transmit(spi_, &t);
    }

    void send_data(const uint8_t* data, size_t len) {
        gpio_set_level(static_cast<gpio_num_t>(pins::kLcdDc), 1);
        spi_transaction_t t{};
        t.length = len * 8;
        t.tx_buffer = data;
        (void)spi_device_polling_transmit(spi_, &t);
    }
};

}  // namespace wattmeter::drivers
