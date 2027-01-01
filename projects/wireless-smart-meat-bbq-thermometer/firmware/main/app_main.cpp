/**
 * RoastProbe BLE (#85) — ESP32-C3 Dual-Probe Smart Meat & BBQ Thermometer Hub
 * ESP-IDF v5.x Application Entrypoint (BLE GATT + Wi-Fi WebSocket + Dual Probe + 90dB Buzzer)
 *
 * License: MIT (Copyright 2026 Creative Guild Contributors)
 */

#include <cstdio>
#include <cstring>

#include "board_pins.hpp"
#include "ble_protocol.hpp"
#include "roast_presets.hpp"
#include "sensor_frontend.hpp"
#include "thermal_predictor.hpp"

#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "driver/ledc.h"
#include "driver/spi_master.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs_flash.h"

namespace {

constexpr const char* kTag = "roastprobe";

#ifndef CONFIG_ROASTPROBE_USE_MAX31855
constexpr roast::SensorType kActiveSensor = roast::SensorType::PT1000_ADS1115;
#else
constexpr roast::SensorType kActiveSensor = roast::SensorType::KTYPE_MAX31855;
#endif

i2c_master_bus_handle_t g_i2c_bus = nullptr;
i2c_master_dev_handle_t g_ads1115_dev = nullptr;
spi_device_handle_t g_tc_a_dev = nullptr;
spi_device_handle_t g_tc_b_dev = nullptr;

void init_gpio_and_buzzer() {
    gpio_config_t btn_cfg{};
    btn_cfg.pin_bit_mask =
        (1ULL << roast::pins::kBtnMinus) |
        (1ULL << roast::pins::kBtnPlus) |
        (1ULL << roast::pins::kBtnPreset);
    btn_cfg.mode = GPIO_MODE_INPUT;
    btn_cfg.pull_up_en = GPIO_PULLUP_ENABLE;
    btn_cfg.pull_down_en = GPIO_PULLDOWN_DISABLE;
    gpio_config(&btn_cfg);

    ledc_timer_config_t tcfg{};
    tcfg.speed_mode = LEDC_LOW_SPEED_MODE;
    tcfg.duty_resolution = LEDC_TIMER_10_BIT;
    tcfg.timer_num = LEDC_TIMER_0;
    tcfg.freq_hz = roast::pins::kBuzzerFreqHz;
    tcfg.clk_cfg = LEDC_AUTO_CLK;
    ledc_timer_config(&tcfg);

    ledc_channel_config_t ccfg{};
    ccfg.gpio_num = roast::pins::kBuzzerPwm;
    ccfg.speed_mode = LEDC_LOW_SPEED_MODE;
    ccfg.channel = LEDC_CHANNEL_0;
    ccfg.timer_sel = LEDC_TIMER_0;
    ccfg.duty = 0;
    ledc_channel_config(&ccfg);
}

void set_buzzer_output(bool on) {
    // 50% duty at 4 kHz maximizes piezo/magnetic resonance (>=90 dB @ 10 cm on 5V rail)
    ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, on ? 512 : 0);
    ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0);
}

void init_sensors() {
    if constexpr (kActiveSensor == roast::SensorType::PT1000_ADS1115) {
        i2c_master_bus_config_t bus_cfg{};
        bus_cfg.i2c_port = I2C_NUM_0;
        bus_cfg.sda_io_num = static_cast<gpio_num_t>(roast::pins::kI2cSda);
        bus_cfg.scl_io_num = static_cast<gpio_num_t>(roast::pins::kI2cScl);
        bus_cfg.clk_source = I2C_CLK_SRC_DEFAULT;
        bus_cfg.glitch_ignore_cnt = 7;
        bus_cfg.flags.enable_internal_pullup = true;
        ESP_ERROR_CHECK(i2c_new_master_bus(&bus_cfg, &g_i2c_bus));

        i2c_device_config_t dev_cfg{};
        dev_cfg.dev_addr_length = I2C_ADDR_BIT_LEN_7;
        dev_cfg.device_address = roast::pins::kAds1115I2cAddr;
        dev_cfg.scl_speed_hz = 100000;
        ESP_ERROR_CHECK(i2c_master_bus_add_device(g_i2c_bus, &dev_cfg, &g_ads1115_dev));
    } else {
        spi_bus_config_t spi_cfg{};
        spi_cfg.miso_io_num = roast::pins::kSpiMiso;
        spi_cfg.mosi_io_num = roast::pins::kSpiMosi;
        spi_cfg.sclk_io_num = roast::pins::kSpiSck;
        spi_cfg.quadwp_io_num = -1;
        spi_cfg.quadhd_io_num = -1;
        ESP_ERROR_CHECK(spi_bus_initialize(SPI2_HOST, &spi_cfg, SPI_DMA_CH_AUTO));

        spi_device_interface_config_t dev_a{};
        dev_a.clock_speed_hz = 1000000;
        dev_a.mode = 0;
        dev_a.spics_io_num = roast::pins::kTcCsA;
        dev_a.queue_size = 1;
        ESP_ERROR_CHECK(spi_bus_add_device(SPI2_HOST, &dev_a, &g_tc_a_dev));

        spi_device_interface_config_t dev_b = dev_a;
        dev_b.spics_io_num = roast::pins::kTcCsB;
        ESP_ERROR_CHECK(spi_bus_add_device(SPI2_HOST, &dev_b, &g_tc_b_dev));
    }
}

roast::ProbeSample read_ads1115_channel(uint8_t single_ended_mux) {
    // ADS1115 single-shot conversion: PGA = +/-4.096V (0.125mV/LSB), 128 SPS
    const uint16_t mux_bits = static_cast<uint16_t>((0x04 + (single_ended_mux & 0x03)) << 12);
    const uint16_t config_word = 0x8000 | mux_bits | 0x0200 | 0x0100 | 0x0080 | 0x0003;
    uint8_t wr[3] = {0x01, static_cast<uint8_t>(config_word >> 8), static_cast<uint8_t>(config_word & 0xFF)};
    if (i2c_master_transmit(g_ads1115_dev, wr, sizeof(wr), 50) != ESP_OK) {
        roast::ProbeSample err{};
        err.fault = roast::ProbeFault::OPEN_CIRCUIT;
        return err;
    }
    vTaskDelay(pdMS_TO_TICKS(10));
    uint8_t reg_conv = 0x00;
    uint8_t rd[2] = {0, 0};
    if (i2c_master_transmit_receive(g_ads1115_dev, &reg_conv, 1, rd, 2, 50) != ESP_OK) {
        roast::ProbeSample err{};
        err.fault = roast::ProbeFault::OPEN_CIRCUIT;
        return err;
    }
    const int16_t raw = static_cast<int16_t>((static_cast<uint16_t>(rd[0]) << 8) | rd[1]);
    const float voltage = static_cast<float>(raw) * (4.096f / 32768.0f);
    return roast::decode_pt1000_voltage(voltage);
}

roast::ProbeSample read_max31855_channel(spi_device_handle_t dev) {
    uint8_t rx[4] = {0, 0, 0, 0};
    spi_transaction_t t{};
    t.length = 32;
    t.rx_buffer = rx;
    if (spi_device_polling_transmit(dev, &t) != ESP_OK) {
        roast::ProbeSample err{};
        err.fault = roast::ProbeFault::OPEN_CIRCUIT;
        return err;
    }
    const uint32_t word =
        (static_cast<uint32_t>(rx[0]) << 24) |
        (static_cast<uint32_t>(rx[1]) << 16) |
        (static_cast<uint32_t>(rx[2]) << 8) |
        static_cast<uint32_t>(rx[3]);
    return roast::decode_max31855_raw(word);
}

}  // namespace

extern "C" void app_main(void) {
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ret = nvs_flash_init();
    }
    ESP_ERROR_CHECK(ret);

    init_gpio_and_buzzer();
    init_sensors();

    roast::PresetId active_preset = roast::PresetId::STEAK_MEDIUM_RARE;
    roast::ThermalPredictor predictor;
    predictor.apply_preset(active_preset);

    roast::ProbeHealthMonitor health_a;
    roast::ProbeHealthMonitor health_b;

    ESP_LOGI(kTag, "RoastProbe BLE Rev 2.0 booted (BLE Service %s)", roast::pins::kBleServiceUuid);

    uint32_t tick_count = 0;
    bool prev_minus = true, prev_plus = true, prev_preset = true;
    const int64_t t0_us = esp_timer_get_time();

    while (true) {
        // 1. Poll 3 tactile buttons (active low with falling-edge detection)
        const bool cur_minus = gpio_get_level(static_cast<gpio_num_t>(roast::pins::kBtnMinus)) != 0;
        const bool cur_plus = gpio_get_level(static_cast<gpio_num_t>(roast::pins::kBtnPlus)) != 0;
        const bool cur_preset = gpio_get_level(static_cast<gpio_num_t>(roast::pins::kBtnPreset)) != 0;

        if (prev_minus && !cur_minus) {
            active_preset = roast::PresetId::CUSTOM;
            predictor.set_target_temp(predictor.config().target_temp_c - 1.0f);
        }
        if (prev_plus && !cur_plus) {
            active_preset = roast::PresetId::CUSTOM;
            predictor.set_target_temp(predictor.config().target_temp_c + 1.0f);
        }
        if (prev_preset && !cur_preset) {
            active_preset = roast::next_preset(active_preset);
            predictor.apply_preset(active_preset);
        }
        prev_minus = cur_minus;
        prev_plus = cur_plus;
        prev_preset = cur_preset;

        // 2. Sample Probe A (Core) & Probe B (Ambient) at 2 Hz
        roast::ProbeSample raw_a, raw_b;
        if constexpr (kActiveSensor == roast::SensorType::PT1000_ADS1115) {
            raw_a = read_ads1115_channel(0);
            raw_b = read_ads1115_channel(2);
        } else {
            raw_a = read_max31855_channel(g_tc_a_dev);
            raw_b = read_max31855_channel(g_tc_b_dev);
        }

        const auto filt_a = health_a.filter(raw_a, 0.5f);
        const auto filt_b = health_b.filter(raw_b, 0.5f);

        const double elapsed_sec = static_cast<double>(esp_timer_get_time() - t0_us) * 1e-6;
        const auto out = predictor.update(elapsed_sec, filt_a, filt_b);

        // 3. Drive 90 dB Buzzer (pulsed 2 Hz cadence for carryover/target/fault)
        set_buzzer_output(out.buzzer_active && ((tick_count % 2) == 0));

        // 4. Pack 20-byte BLE GATT telemetry frame at 1 Hz (ready for NimBLE notify & WS broadcast)
        if ((tick_count % 2) == 0) {
            roast::TelemetryPacket pkt{};
            pkt.core_temp_c = out.core_filtered_c;
            pkt.ambient_temp_c = out.ambient_filtered_c;
            pkt.target_temp_c = out.target_temp_c;
            pkt.carryover_pull_temp_c = out.carryover_pull_temp_c;
            pkt.eta_seconds = out.eta_seconds;
            pkt.slope_c_per_min = out.slope_c_per_min;
            pkt.preset_id = active_preset;
            pkt.cook_state = out.state;
            pkt.probe_a_fault = out.probe_a_fault;
            pkt.probe_b_fault = out.probe_b_fault;
            pkt.buzzer_muted = predictor.is_muted();
            pkt.sensor_ktype = (kActiveSensor == roast::SensorType::KTYPE_MAX31855);
            pkt.usb_powered = true;

            uint8_t frame[roast::kTelemetryFrameBytes];
            roast::encode_telemetry_frame(pkt, frame);
            ESP_LOGI(
                kTag,
                "Core=%.2fC Amb=%.2fC Target=%.1fC Pull=%.1fC Slope=%.2fC/m ETA=%lds State=%u CRC=0x%02X",
                pkt.core_temp_c,
                pkt.ambient_temp_c,
                pkt.target_temp_c,
                pkt.carryover_pull_temp_c,
                pkt.slope_c_per_min,
                static_cast<long>(pkt.eta_seconds),
                static_cast<unsigned>(pkt.cook_state),
                frame[19]);
        }

        ++tick_count;
        vTaskDelay(pdMS_TO_TICKS(500));
    }
}
