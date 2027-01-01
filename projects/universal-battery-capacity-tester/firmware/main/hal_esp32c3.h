#pragma once

#include <cstdint>

#include "cellcheck_types.h"

namespace cellcheck {

/// Hardware Abstraction Layer for CellCheck Pro (ESP32-C3 + ADS1115 + LM324 + SH1106 + PCF8574).
class HalEsp32C3 {
public:
    bool init();
    float read_cell_voltage_v(uint8_t ch_zero_idx);
    float read_ntc_temp_c(uint8_t ch_zero_idx);
    void set_load_current_a(uint8_t ch_zero_idx, float current_a);
    void set_fan_pwm_percent(uint8_t percent);
    void update_channel_leds(const ChannelSnapshot snaps[kNumChannels]);
    void render_oled(const ChannelSnapshot snaps[kNumChannels], uint8_t fan_pct);
    uint8_t read_buttons_mask();
    bool read_serial_line(char* out_buf, size_t max_len);
    void write_serial_line(const char* line, size_t len);
};

}  // namespace cellcheck
