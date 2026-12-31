#include "led_pwm.hpp"

#include <algorithm>
#include <cmath>

#include "board_pins.h"
#include "driver/ledc.h"

namespace zensand_hw {

void LedPwmDimmer::init() {
    ledc_timer_config_t timer_cfg{};
    timer_cfg.speed_mode = LEDC_LOW_SPEED_MODE;
    timer_cfg.duty_resolution = LEDC_TIMER_10_BIT;
    timer_cfg.timer_num = LEDC_TIMER_0;
    timer_cfg.freq_hz = 20000;  // 20 kHz flicker-free, above audible range
    timer_cfg.clk_cfg = LEDC_AUTO_CLK;
    ledc_timer_config(&timer_cfg);

    ledc_channel_config_t ch_cfg{};
    ch_cfg.gpio_num = PIN_LED_PWM;
    ch_cfg.speed_mode = LEDC_LOW_SPEED_MODE;
    ch_cfg.channel = LEDC_CHANNEL_0;
    ch_cfg.intr_type = LEDC_INTR_DISABLE;
    ch_cfg.timer_sel = LEDC_TIMER_0;
    ch_cfg.duty = 0;
    ch_cfg.hpoint = 0;
    ledc_channel_config(&ch_cfg);

    set_brightness(brightness_pct_, enabled_);
}

void LedPwmDimmer::set_brightness(uint8_t percent, bool enabled) {
    brightness_pct_ = std::min<uint8_t>(100, percent);
    enabled_ = enabled;

    uint32_t duty = 0;
    if (enabled_ && brightness_pct_ > 0) {
        // Perceptual gamma 2.2 dimming curve for smooth warm-white COB transitions
        const double norm = static_cast<double>(brightness_pct_) / 100.0;
        duty = static_cast<uint32_t>(std::llround(std::pow(norm, 2.2) * 1023.0));
    }
    ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, duty);
    ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0);
}

}  // namespace zensand_hw
