#include "morsedot_hal/hardware_io.hpp"

#include "driver/gpio.h"
#include "driver/ledc.h"
#include "morsedot_hal/board_pins.hpp"

namespace morsedot_hal {

esp_err_t HardwareIo::init() {
  gpio_config_t in_cfg{};
  in_cfg.pin_bit_mask = (1ULL << kPinMuteBtn) | (1ULL << kPinTestBtn);
  in_cfg.mode = GPIO_MODE_INPUT;
  in_cfg.pull_up_en = GPIO_PULLUP_ENABLE;
  in_cfg.pull_down_en = GPIO_PULLDOWN_DISABLE;
  ESP_ERROR_CHECK(gpio_config(&in_cfg));

  gpio_config_t led_cfg{};
  led_cfg.pin_bit_mask = (1ULL << kPinStatusLed);
  led_cfg.mode = GPIO_MODE_OUTPUT;
  ESP_ERROR_CHECK(gpio_config(&led_cfg));

  ledc_timer_config_t timer_cfg{};
  timer_cfg.speed_mode = LEDC_LOW_SPEED_MODE;
  timer_cfg.timer_num = LEDC_TIMER_0;
  timer_cfg.duty_resolution = LEDC_TIMER_10_BIT;
  timer_cfg.freq_hz = 690;
  timer_cfg.clk_cfg = LEDC_AUTO_CLK;
  ESP_ERROR_CHECK(ledc_timer_config(&timer_cfg));

  ledc_channel_config_t ch_cfg{};
  ch_cfg.gpio_num = kPinBuzzer;
  ch_cfg.speed_mode = LEDC_LOW_SPEED_MODE;
  ch_cfg.channel = LEDC_CHANNEL_0;
  ch_cfg.timer_sel = LEDC_TIMER_0;
  ch_cfg.duty = 0;
  return ledc_channel_config(&ch_cfg);
}

ButtonEvents HardwareIo::poll_buttons() {
  ButtonEvents ev{};
  bool mute_low = (gpio_get_level(static_cast<gpio_num_t>(kPinMuteBtn)) == 0);
  bool test_low = (gpio_get_level(static_cast<gpio_num_t>(kPinTestBtn)) == 0);
  ev.mute_pressed = mute_low && !prev_mute_low_;
  ev.test_pressed = test_low && !prev_test_low_;
  prev_mute_low_ = mute_low;
  prev_test_low_ = test_low;
  return ev;
}

void HardwareIo::set_buzzer_freq(uint16_t freq_hz) {
  if (freq_hz == 0) {
    ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, 0);
    ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0);
    return;
  }
  ledc_set_freq(LEDC_LOW_SPEED_MODE, LEDC_TIMER_0, freq_hz);
  ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, 256);  // 25% gentle duty cycle
  ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0);
}

void HardwareIo::set_status_led(bool on) {
  gpio_set_level(static_cast<gpio_num_t>(kPinStatusLed), on ? 1 : 0);
}

}  // namespace morsedot_hal
