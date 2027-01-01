#include "hal_esp32c3.h"

#include "cellcheck_algo.h"

#ifdef ESP_PLATFORM
#include <cstdio>
#include <cstring>

#include "driver/i2c_master.h"
#include "driver/ledc.h"
#include "driver/usb_serial_jtag.h"
#include "esp_adc/adc_oneshot.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

namespace cellcheck {

namespace {
constexpr gpio_num_t kPinI2cSda = GPIO_NUM_8;
constexpr gpio_num_t kPinI2cScl = GPIO_NUM_9;
constexpr gpio_num_t kPinFanPwm = GPIO_NUM_20;
constexpr gpio_num_t kPinLoadPwm[kNumChannels] = {GPIO_NUM_5, GPIO_NUM_6, GPIO_NUM_7, GPIO_NUM_10};
constexpr adc_channel_t kNtcAdcCh[kNumChannels] = {ADC_CHANNEL_0, ADC_CHANNEL_1, ADC_CHANNEL_3, ADC_CHANNEL_4};

constexpr uint8_t kAddrAds1115 = 0x48;
constexpr uint8_t kAddrOledSh1106 = 0x3C;
constexpr uint8_t kAddrPcf8574 = 0x20;
constexpr float kAdsLsbVolt = 0.0001875f;  // PGA +/-6.144V (0.1875 mV/LSB)

i2c_master_bus_handle_t s_i2c_bus = nullptr;
i2c_master_dev_handle_t s_ads_dev = nullptr;
i2c_master_dev_handle_t s_pcf_dev = nullptr;
i2c_master_dev_handle_t s_oled_dev = nullptr;
adc_oneshot_unit_handle_t s_adc_handle = nullptr;
}  // namespace

bool HalEsp32C3::init() {
    i2c_master_bus_config_t bus_cfg = {};
    bus_cfg.i2c_port = I2C_NUM_0;
    bus_cfg.sda_io_num = kPinI2cSda;
    bus_cfg.scl_io_num = kPinI2cScl;
    bus_cfg.clk_source = I2C_CLK_SRC_DEFAULT;
    bus_cfg.glitch_ignore_cnt = 7;
    if (i2c_new_master_bus(&bus_cfg, &s_i2c_bus) != ESP_OK) return false;

    auto add_dev = [](uint8_t addr, i2c_master_dev_handle_t* out) {
        i2c_device_config_t dev_cfg = {};
        dev_cfg.dev_addr_length = I2C_ADDR_BIT_LEN_7;
        dev_cfg.device_address = addr;
        dev_cfg.scl_speed_hz = 400000;
        return i2c_master_bus_add_device(s_i2c_bus, &dev_cfg, out) == ESP_OK;
    };
    add_dev(kAddrAds1115, &s_ads_dev);
    add_dev(kAddrPcf8574, &s_pcf_dev);
    add_dev(kAddrOledSh1106, &s_oled_dev);

    // Configure 10-bit LEDC PWM @ 39kHz for 4x CC electronic loads + 5V fan
    ledc_timer_config_t tcfg = {};
    tcfg.speed_mode = LEDC_LOW_SPEED_MODE;
    tcfg.duty_resolution = LEDC_TIMER_10_BIT;
    tcfg.timer_num = LEDC_TIMER_0;
    tcfg.freq_hz = 39000;
    tcfg.clk_cfg = LEDC_AUTO_CLK;
    ledc_timer_config(&tcfg);

    for (int i = 0; i < kNumChannels; ++i) {
        ledc_channel_config_t ccfg = {};
        ccfg.speed_mode = LEDC_LOW_SPEED_MODE;
        ccfg.channel = static_cast<ledc_channel_t>(LEDC_CHANNEL_0 + i);
        ccfg.timer_sel = LEDC_TIMER_0;
        ccfg.gpio_num = kPinLoadPwm[i];
        ccfg.duty = 0;
        ledc_channel_config(&ccfg);
    }
    ledc_channel_config_t fcfg = {};
    fcfg.speed_mode = LEDC_LOW_SPEED_MODE;
    fcfg.channel = LEDC_CHANNEL_4;
    fcfg.timer_sel = LEDC_TIMER_0;
    fcfg.gpio_num = kPinFanPwm;
    fcfg.duty = 0;
    ledc_channel_config(&fcfg);

    // Configure ESP32-C3 ADC1 for 4x NTC channels
    adc_oneshot_unit_init_cfg_t adc_init = {};
    adc_init.unit_id = ADC_UNIT_1;
    adc_oneshot_new_unit(&adc_init, &s_adc_handle);
    adc_oneshot_chan_cfg_t ch_cfg = {};
    ch_cfg.bitwidth = ADC_BITWIDTH_12;
    ch_cfg.atten = ADC_ATTEN_DB_12;
    for (int i = 0; i < kNumChannels; ++i) {
        adc_oneshot_config_channel(s_adc_handle, kNtcAdcCh[i], &ch_cfg);
    }

    usb_serial_jtag_driver_config_t usb_cfg = USB_SERIAL_JTAG_DRIVER_CONFIG_DEFAULT();
    usb_serial_jtag_driver_install(&usb_cfg);
    return true;
}

float HalEsp32C3::read_cell_voltage_v(uint8_t ch_zero_idx) {
    if (!s_ads_dev || ch_zero_idx >= kNumChannels) return 0.0f;
    // ADS1115 Single-shot conversion: OS=1, MUX=AIN0..3 vs GND (0b100..0b111), PGA=+/-6.144V (000), DR=860SPS
    const uint16_t mux = static_cast<uint16_t>(0x4 + ch_zero_idx) << 12;
    const uint16_t cfg = 0x8000 | mux | 0x0100 | 0x00E3;
    uint8_t tx[3] = {0x01, static_cast<uint8_t>(cfg >> 8), static_cast<uint8_t>(cfg & 0xFF)};
    i2c_master_transmit(s_ads_dev, tx, sizeof(tx), 20);
    vTaskDelay(pdMS_TO_TICKS(3));
    uint8_t reg = 0x00;
    uint8_t rx[2] = {0, 0};
    i2c_master_transmit_receive(s_ads_dev, &reg, 1, rx, 2, 20);
    const int16_t raw = static_cast<int16_t>((rx[0] << 8) | rx[1]);
    return static_cast<float>(raw) * kAdsLsbVolt;
}

float HalEsp32C3::read_ntc_temp_c(uint8_t ch_zero_idx) {
    if (!s_adc_handle || ch_zero_idx >= kNumChannels) return 25.0f;
    int raw = 2048;
    adc_oneshot_read(s_adc_handle, kNtcAdcCh[ch_zero_idx], &raw);
    const float v_ratio = static_cast<float>(raw) / 4095.0f;
    return ntc_voltage_ratio_to_celsius(v_ratio);
}

void HalEsp32C3::set_load_current_a(uint8_t ch_zero_idx, float current_a) {
    if (ch_zero_idx >= kNumChannels) return;
    // V_SET = I_LOAD * 1.0 Ohm. Full-scale 3.3V PWM -> duty = (I_LOAD / 3.3V) * 1023
    const float clamped = (current_a <= 0.01f) ? 0.0f : clamp_current_a(current_a);
    const uint32_t duty = static_cast<uint32_t>((clamped / 3.3f) * 1023.0f);
    ledc_set_duty(LEDC_LOW_SPEED_MODE, static_cast<ledc_channel_t>(LEDC_CHANNEL_0 + ch_zero_idx), duty);
    ledc_update_duty(LEDC_LOW_SPEED_MODE, static_cast<ledc_channel_t>(LEDC_CHANNEL_0 + ch_zero_idx));
}

void HalEsp32C3::set_fan_pwm_percent(uint8_t percent) {
    const uint32_t duty = (static_cast<uint32_t>(percent) * 1023U) / 100U;
    ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_4, duty);
    ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_4);
}

void HalEsp32C3::update_channel_leds(const ChannelSnapshot snaps[kNumChannels]) {
    if (!s_pcf_dev) return;
    // PCF8574 P0..P3 active-low channel status LEDs; P4..P7 kept high for button inputs
    uint8_t mask = 0xFF;
    for (int i = 0; i < kNumChannels; ++i) {
        if (snaps[i].state == ChannelState::DISCHARGING || snaps[i].state == ChannelState::DONE) {
            mask &= static_cast<uint8_t>(~(1U << i));
        }
    }
    i2c_master_transmit(s_pcf_dev, &mask, 1, 10);
}

void HalEsp32C3::render_oled(const ChannelSnapshot snaps[kNumChannels], uint8_t fan_pct) {
    (void)snaps;
    (void)fan_pct;
    // SH1106 128x64 page buffer push over s_oled_dev (0x3C)
}

uint8_t HalEsp32C3::read_buttons_mask() {
    if (!s_pcf_dev) return 0;
    uint8_t val = 0xFF;
    i2c_master_receive(s_pcf_dev, &val, 1, 10);
    return static_cast<uint8_t>((~val >> 4) & 0x07);
}

bool HalEsp32C3::read_serial_line(char* out_buf, size_t max_len) {
    static char rx_acc[256];
    static size_t rx_len = 0;
    uint8_t ch = 0;
    while (usb_serial_jtag_read_bytes(&ch, 1, 0) == 1) {
        if (ch == '\n' || ch == '\r') {
            if (rx_len > 0) {
                const size_t n = (rx_len < max_len - 1) ? rx_len : (max_len - 1);
                std::memcpy(out_buf, rx_acc, n);
                out_buf[n] = '\0';
                rx_len = 0;
                return true;
            }
        } else if (rx_len + 1 < sizeof(rx_acc)) {
            rx_acc[rx_len++] = static_cast<char>(ch);
        }
    }
    return false;
}

void HalEsp32C3::write_serial_line(const char* line, size_t len) {
    usb_serial_jtag_write_bytes(line, len, pdMS_TO_TICKS(10));
}

}  // namespace cellcheck
#endif  // ESP_PLATFORM
