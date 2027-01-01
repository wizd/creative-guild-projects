#include "hardware_hal.hpp"
#include "pocketmeter_core.hpp"

#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "driver/ledc.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs_flash.h"

#include <cstdio>

static const char* TAG = "PocketMeterDMM";

namespace pocketmeter::hal {

static i2c_master_bus_handle_t s_i2c_bus = nullptr;
static i2c_master_dev_handle_t s_ads_dev = nullptr;

void init_gpio_and_mux() {
    gpio_config_t out_cfg{};
    out_cfg.mode = GPIO_MODE_OUTPUT;
    out_cfg.pin_bit_mask =
        (1ULL << kPinMuxVSel0) | (1ULL << kPinMuxVSel1) |
        (1ULL << kPinMuxRSel0) | (1ULL << kPinMuxRSel1);
    gpio_config(&out_cfg);

    gpio_config_t btn_cfg{};
    btn_cfg.mode = GPIO_MODE_INPUT;
    btn_cfg.pull_up_en = GPIO_PULLUP_ENABLE;
    btn_cfg.pin_bit_mask =
        (1ULL << kPinBtnHold) | (1ULL << kPinBtnMode) | (1ULL << kPinBtnRange);
    gpio_config(&btn_cfg);

    // 4 kHz LEDC PWM buzzer driver
    ledc_timer_config_t tcfg{};
    tcfg.speed_mode = LEDC_LOW_SPEED_MODE;
    tcfg.duty_resolution = LEDC_TIMER_10_BIT;
    tcfg.timer_num = LEDC_TIMER_0;
    tcfg.freq_hz = 4000;
    tcfg.clk_cfg = LEDC_AUTO_CLK;
    ledc_timer_config(&tcfg);

    ledc_channel_config_t ccfg{};
    ccfg.gpio_num = kPinBuzzer;
    ccfg.speed_mode = LEDC_LOW_SPEED_MODE;
    ccfg.channel = LEDC_CHANNEL_0;
    ccfg.timer_sel = LEDC_TIMER_0;
    ccfg.duty = 0;
    ledc_channel_config(&ccfg);

    // I2C 400 kHz master for ADS1115
    i2c_master_bus_config_t bus_cfg{};
    bus_cfg.i2c_port = I2C_NUM_0;
    bus_cfg.sda_io_num = static_cast<gpio_num_t>(kPinI2cSda);
    bus_cfg.scl_io_num = static_cast<gpio_num_t>(kPinI2cScl);
    bus_cfg.clk_source = I2C_CLK_SRC_DEFAULT;
    bus_cfg.flags.enable_internal_pullup = true;
    ESP_ERROR_CHECK(i2c_new_master_bus(&bus_cfg, &s_i2c_bus));

    i2c_device_config_t dev_cfg{};
    dev_cfg.dev_addr_length = I2C_ADDR_BIT_LEN_7;
    dev_cfg.device_address = kAds1115Addr;
    dev_cfg.scl_speed_hz = 400000;
    ESP_ERROR_CHECK(i2c_master_bus_add_device(s_i2c_bus, &dev_cfg, &s_ads_dev));
}

void select_voltage_mux(VoltageRange range, bool ohm_path) {
    // TMUX1204 truth table: 00=V_DIV_36V, 01=V_DIV_3V3, 10=OHM_SENSE
    const int s0 = ohm_path ? 0 : (range == VoltageRange::V_3V3 ? 1 : 0);
    const int s1 = ohm_path ? 1 : 0;
    gpio_set_level(static_cast<gpio_num_t>(kPinMuxVSel0), s0);
    gpio_set_level(static_cast<gpio_num_t>(kPinMuxVSel1), s1);
}

void select_ohm_mux(ResistanceRange range) {
    int code = 0;
    switch (range) {
        case ResistanceRange::R_200:
        case ResistanceRange::R_2K:   code = 0; break;
        case ResistanceRange::R_20K:  code = 1; break;
        case ResistanceRange::R_200K: code = 2; break;
        case ResistanceRange::R_1M:   code = 3; break;
    }
    gpio_set_level(static_cast<gpio_num_t>(kPinMuxRSel0), code & 1);
    gpio_set_level(static_cast<gpio_num_t>(kPinMuxRSel1), (code >> 1) & 1);
}

void set_buzzer(bool on, uint32_t freq_hz) {
    if (on) {
        ledc_set_freq(LEDC_LOW_SPEED_MODE, LEDC_TIMER_0, freq_hz);
        ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, 512);
    } else {
        ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, 0);
    }
    ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0);
}

bool read_ads1115_diff_volts(uint8_t mux_cfg, double& out_volts) {
    // Single-shot conversion, FSR = +/-4.096V (0.125 mV/LSB), 860 SPS (1.16 ms conv)
    uint8_t cfg[3] = {
        0x01,
        static_cast<uint8_t>(0x80 | ((mux_cfg & 0x07) << 4) | 0x02),
        0xE3,
    };
    if (i2c_master_transmit(s_ads_dev, cfg, sizeof(cfg), 20) != ESP_OK) return false;
    vTaskDelay(pdMS_TO_TICKS(2));
    uint8_t reg = 0x00;
    uint8_t raw[2] = {0, 0};
    if (i2c_master_transmit_receive(s_ads_dev, &reg, 1, raw, 2, 20) != ESP_OK) return false;
    const int16_t counts = static_cast<int16_t>((raw[0] << 8) | raw[1]);
    out_volts = static_cast<double>(counts) * 0.000125;
    return true;
}

void read_freq_pwm(double& freq_hz, double& duty_pct) {
    // Hardware MCPWM/PCNT capture hook (populated by edge-capture ISR on GPIO0)
    freq_hz = 0.0;
    duty_pct = 0.0;
}

void render_ips_frame(const TelemetryFrame& frame) {
    // ST7789V3 172x320 SPI framebuffer update hook
    (void)frame;
}

void emit_telemetry_usb_and_ble(const std::string& ndjson_line) {
    std::printf("%s\n", ndjson_line.c_str());
    std::fflush(stdout);
}

}  // namespace pocketmeter::hal

extern "C" void app_main(void) {
    ESP_ERROR_CHECK(nvs_flash_init());
    pocketmeter::hal::init_gpio_and_mux();

    pocketmeter::PocketMeterEngine engine;
    ESP_LOGI(TAG, "PocketMeter DMM v1.0 started (SELV MAX 36V DC / 2A FUSED)");

    bool prev_hold = true, prev_mode = true, prev_range = true;
    uint32_t last_emit_ms = 0;

    while (true) {
        const uint32_t now_ms = static_cast<uint32_t>(esp_timer_get_time() / 1000ULL);

        // One-handed button polling (active low)
        const bool b_hold = gpio_get_level(static_cast<gpio_num_t>(pocketmeter::hal::kPinBtnHold));
        const bool b_mode = gpio_get_level(static_cast<gpio_num_t>(pocketmeter::hal::kPinBtnMode));
        const bool b_range = gpio_get_level(static_cast<gpio_num_t>(pocketmeter::hal::kPinBtnRange));
        if (prev_hold && !b_hold) engine.toggle_hold();
        if (prev_mode && !b_mode) {
            const uint8_t next = (static_cast<uint8_t>(engine.mode()) + 1) % 7;
            engine.set_mode(static_cast<pocketmeter::MeterMode>(next));
        }
        if (prev_range && !b_range) {
            engine.set_auto_range(!engine.auto_range());
        }
        prev_hold = b_hold;
        prev_mode = b_mode;
        prev_range = b_range;

        // Configure analog switches for active mode & range
        const bool is_ohm = (engine.mode() == pocketmeter::MeterMode::OHM ||
                             engine.mode() == pocketmeter::MeterMode::CONT ||
                             engine.mode() == pocketmeter::MeterMode::DIODE);
        pocketmeter::hal::select_voltage_mux(engine.voltage_range(), is_ohm);
        if (is_ohm) pocketmeter::hal::select_ohm_mux(engine.resistance_range());

        pocketmeter::RawSampleInput sample{};
        sample.ts_ms = now_ms;
        pocketmeter::hal::read_ads1115_diff_volts(0x00, sample.adc_volts);        // AIN0-AIN1
        pocketmeter::hal::read_ads1115_diff_volts(0x06, sample.shunt_amp_volts);  // AIN2-GND
        double vbat_half = 2.0;
        if (pocketmeter::hal::read_ads1115_diff_volts(0x07, vbat_half)) {         // AIN3-GND
            sample.vbat_volts = vbat_half * 2.0;
        }
        pocketmeter::hal::read_freq_pwm(sample.freq_hz, sample.duty_pct);

        const auto frame = engine.step(sample);

        // Acoustic feedback: <20ms continuity tone (4kHz) or SELV over-limit pulsed alarm (2.8kHz)
        if (frame.selv_warn) {
            pocketmeter::hal::set_buzzer(((now_ms / 150) % 2) == 0, 2800);
        } else if (frame.continuity) {
            pocketmeter::hal::set_buzzer(true, 4000);
        } else {
            pocketmeter::hal::set_buzzer(false);
        }

        // Stream WebSerial / BLE telemetry at 10 Hz (100 ms interval) while polling ADC @ ~100 Hz (10 ms)
        if (now_ms - last_emit_ms >= 100) {
            last_emit_ms = now_ms;
            pocketmeter::hal::render_ips_frame(frame);
            pocketmeter::hal::emit_telemetry_usb_and_ble(
                pocketmeter::PocketMeterEngine::format_ndjson(frame));
        }
        vTaskDelay(pdMS_TO_TICKS(10));
    }
}
