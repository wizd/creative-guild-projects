#include "hal_drivers.hpp"
#include "ina226_codec.hpp"
#include "minipsu_config.hpp"
#include "tps55288_codec.hpp"

#ifdef ESP_PLATFORM
#include <cmath>
#include <cstring>
#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "driver/usb_serial_jtag.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_timer.h"

namespace minipsu {

namespace {

class Esp32C3Hal final : public HardwareHal {
public:
    bool init() override {
        // Output MOSFET gate enable (starts safely OFF)
        gpio_config_t out_cfg{};
        out_cfg.pin_bit_mask = (1ULL << kPinOutEn) | (1ULL << kPinTpsEn);
        out_cfg.mode = GPIO_MODE_OUTPUT;
        out_cfg.pull_down_en = GPIO_PULLDOWN_ENABLE;
        gpio_config(&out_cfg);
        gpio_set_level(static_cast<gpio_num_t>(kPinOutEn), 0);
        gpio_set_level(static_cast<gpio_num_t>(kPinTpsEn), 1);

        // Physical red OUTPUT emergency button & EC11 encoder inputs
        gpio_config_t in_cfg{};
        in_cfg.pin_bit_mask = (1ULL << kPinBtnOutput) | (1ULL << kPinEncA) | (1ULL << kPinEncB) | (1ULL << kPinEncSw);
        in_cfg.mode = GPIO_MODE_INPUT;
        in_cfg.pull_up_en = GPIO_PULLUP_ENABLE;
        gpio_config(&in_cfg);

        // I2C Master Bus (400 kHz)
        i2c_master_bus_config_t bus_cfg{};
        bus_cfg.i2c_port = I2C_NUM_0;
        bus_cfg.sda_io_num = static_cast<gpio_num_t>(kPinI2cSda);
        bus_cfg.scl_io_num = static_cast<gpio_num_t>(kPinI2cScl);
        bus_cfg.clk_source = I2C_CLK_SRC_DEFAULT;
        bus_cfg.glitch_ignore_cnt = 7;
        bus_cfg.flags.enable_internal_pullup = true;
        if (i2c_new_master_bus(&bus_cfg, &i2c_bus_) != ESP_OK) {
            return false;
        }

        i2c_device_config_t tps_cfg{I2C_ADDR_BIT_LEN_7, kAddrTps55288, 400000, 0, {}};
        i2c_device_config_t ina_cfg{I2C_ADDR_BIT_LEN_7, kAddrIna226, 400000, 0, {}};
        i2c_master_bus_add_device(i2c_bus_, &tps_cfg, &tps_dev_);
        i2c_master_bus_add_device(i2c_bus_, &ina_cfg, &ina_dev_);

        // Configure TPS55288 internal feedback 20mV/LSB range (VOUT_FS = 0x03)
        write_reg8(tps_dev_, tps55288::kRegVoutFs, 0x03);
        write_reg8(tps_dev_, tps55288::kRegMode, 0x20);  // Output disabled at boot

        // Calibrate INA226 (10 mOhm shunt, 250 uA/LSB)
        const uint16_t cal = ina226::compute_calibration(kInaShuntMicroOhms, 250);
        write_reg16(ina_dev_, ina226::kRegConfig, 0x4527);  // 16-sample avg, 1.1ms conv, continuous
        write_reg16(ina_dev_, ina226::kRegCalib, cal);

        // USB Serial JTAG for WebSerial 50Hz telemetry
        usb_serial_jtag_driver_config_t usb_cfg = USB_SERIAL_JTAG_DRIVER_CONFIG_DEFAULT();
        usb_serial_jtag_driver_install(&usb_cfg);

        // ADC1 for NTC thermal sense
        adc_oneshot_unit_init_cfg_t adc_init{ADC_UNIT_1, ADC_RTC_CLK_SRC_DEFAULT, ADC_ULP_MODE_DISABLE};
        adc_oneshot_new_unit(&adc_init, &adc_handle_);
        adc_oneshot_chan_cfg_t chan_cfg{ADC_ATTEN_DB_12, ADC_BITWIDTH_DEFAULT};
        adc_oneshot_config_channel(adc_handle_, ADC_CHANNEL_0, &chan_cfg);

        return true;
    }

    bool configure_buck_boost(uint16_t v_mv, uint16_t i_ma, bool enable) override {
        const auto [lsb, msb] = tps55288::encode_vout_mv(v_mv);
        const uint8_t ilim = tps55288::encode_iout_limit(i_ma, kTpsShuntMicroOhms);
        bool ok = write_reg8(tps_dev_, tps55288::kRegRefLsb, lsb);
        ok &= write_reg8(tps_dev_, tps55288::kRegRefMsb, msb);
        ok &= write_reg8(tps_dev_, tps55288::kRegIoutLim, ilim);
        ok &= write_reg8(tps_dev_, tps55288::kRegMode, enable ? 0xA0 : 0x20);
        return ok;
    }

    void set_output_mosfet(bool enable) override {
        gpio_set_level(static_cast<gpio_num_t>(kPinOutEn), enable ? 1 : 0);
    }

    bool read_sensors(SensorReading& out) override {
        out.timestamp_ms = static_cast<uint32_t>(esp_timer_get_time() / 1000ULL);
        uint16_t raw_bus = 0;
        uint16_t raw_shunt = 0;
        if (!read_reg16(ina_dev_, ina226::kRegBusV, raw_bus) ||
            !read_reg16(ina_dev_, ina226::kRegShuntV, raw_shunt)) {
            return false;
        }
        out.v_out_mv = ina226::raw_bus_to_mv(raw_bus);
        out.i_out_ma = ina226::raw_shunt_to_ma(static_cast<int16_t>(raw_shunt), kInaShuntMicroOhms);

        uint8_t tps_status = 0;
        if (read_reg8(tps_dev_, tps55288::kRegStatus, tps_status)) {
            out.hw_cc_active = tps55288::decode_status(tps_status).ocp;
        }

        // Convert 10k B3950 NTC ADC reading to deci-Celsius
        int adc_raw = 2048;
        if (adc_handle_ && adc_oneshot_read(adc_handle_, ADC_CHANNEL_0, &adc_raw) == ESP_OK) {
            const float ratio = static_cast<float>(adc_raw) / std::max(1.0f, 4095.0f - static_cast<float>(adc_raw));
            const float inv_t = (1.0f / 298.15f) + (std::log(std::max(0.01f, ratio)) / 3950.0f);
            out.temp_deci_c = static_cast<int16_t>((1.0f / inv_t - 273.15f) * 10.0f);
        }
        out.v_in_mv = 20000;  // CH224K negotiated 20V PD rail (validated by PD_PG GPIO1)
        if (gpio_get_level(static_cast<gpio_num_t>(kPinPdPg)) != 0) {
            out.v_in_mv = 5000;
        }
        return true;
    }

    bool poll_physical_estop_pressed() override {
        return gpio_get_level(static_cast<gpio_num_t>(kPinBtnOutput)) == 0;
    }

    int poll_encoder_delta() override {
        // Quadrature decoding handled via lightweight polling or PCNT
        return 0;
    }

    void render_ips_display(const TelemetryFrame&) override {
        // 1.47" 172x320 ST7789V3 SPI framebuffer refresh hook
    }

    void usb_cdc_write_line(std::string_view line) override {
        usb_serial_jtag_write_bytes(line.data(), line.size(), 0);
    }

    bool usb_cdc_read_line(char* buf, size_t max_len) override {
        if (max_len < 2) return false;
        const int n = usb_serial_jtag_read_bytes(buf, max_len - 1, 0);
        if (n <= 0) return false;
        buf[n] = '\0';
        return true;
    }

private:
    bool write_reg8(i2c_master_dev_handle_t dev, uint8_t reg, uint8_t val) {
        const uint8_t tx[2] = {reg, val};
        return i2c_master_transmit(dev, tx, 2, 20) == ESP_OK;
    }
    bool read_reg8(i2c_master_dev_handle_t dev, uint8_t reg, uint8_t& val) {
        return i2c_master_transmit_receive(dev, &reg, 1, &val, 1, 20) == ESP_OK;
    }
    bool write_reg16(i2c_master_dev_handle_t dev, uint8_t reg, uint16_t val) {
        const uint8_t tx[3] = {reg, static_cast<uint8_t>(val >> 8), static_cast<uint8_t>(val & 0xFF)};
        return i2c_master_transmit(dev, tx, 3, 20) == ESP_OK;
    }
    bool read_reg16(i2c_master_dev_handle_t dev, uint8_t reg, uint16_t& val) {
        uint8_t rx[2] = {0, 0};
        if (i2c_master_transmit_receive(dev, &reg, 1, rx, 2, 20) != ESP_OK) return false;
        val = static_cast<uint16_t>((static_cast<uint16_t>(rx[0]) << 8) | rx[1]);
        return true;
    }

    i2c_master_bus_handle_t i2c_bus_ = nullptr;
    i2c_master_dev_handle_t tps_dev_ = nullptr;
    i2c_master_dev_handle_t ina_dev_ = nullptr;
    adc_oneshot_unit_handle_t adc_handle_ = nullptr;
};

}  // namespace

HardwareHal& get_esp32c3_hal() {
    static Esp32C3Hal hal;
    return hal;
}

}  // namespace minipsu
#endif
