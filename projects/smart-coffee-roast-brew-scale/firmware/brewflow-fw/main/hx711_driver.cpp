#include "hx711_driver.hpp"

#include "driver/gpio.h"
#include "esp_rom_sys.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/portmacro.h"

namespace brewflow {

namespace {
portMUX_TYPE g_hx711_mux = portMUX_INITIALIZER_UNLOCKED;
}

Hx711Driver::Hx711Driver(int dout_gpio, int sck_gpio)
    : dout_gpio_(dout_gpio), sck_gpio_(sck_gpio) {}

void Hx711Driver::init() {
  gpio_config_t in_cfg{};
  in_cfg.pin_bit_mask = 1ULL << dout_gpio_;
  in_cfg.mode = GPIO_MODE_INPUT;
  in_cfg.pull_up_en = GPIO_PULLUP_DISABLE;
  in_cfg.pull_down_en = GPIO_PULLDOWN_DISABLE;
  gpio_config(&in_cfg);

  gpio_config_t out_cfg{};
  out_cfg.pin_bit_mask = 1ULL << sck_gpio_;
  out_cfg.mode = GPIO_MODE_OUTPUT;
  gpio_config(&out_cfg);

  gpio_set_level(static_cast<gpio_num_t>(sck_gpio_), 0);
}

bool Hx711Driver::is_ready() const {
  return gpio_get_level(static_cast<gpio_num_t>(dout_gpio_)) == 0;
}

bool Hx711Driver::read_raw(int32_t& out_counts, uint32_t timeout_ms) {
  const int64_t deadline_us = esp_timer_get_time() + static_cast<int64_t>(timeout_ms) * 1000LL;
  while (!is_ready()) {
    if (esp_timer_get_time() >= deadline_us) {
      return false;
    }
    esp_rom_delay_us(50);
  }

  uint32_t raw = 0;
  // Critical section prevents >60us preemption during PD_SCK HIGH (which would sleep HX711)
  portENTER_CRITICAL(&g_hx711_mux);
  for (int i = 0; i < 24; ++i) {
    gpio_set_level(static_cast<gpio_num_t>(sck_gpio_), 1);
    esp_rom_delay_us(1);
    raw = (raw << 1) | static_cast<uint32_t>(gpio_get_level(static_cast<gpio_num_t>(dout_gpio_)));
    gpio_set_level(static_cast<gpio_num_t>(sck_gpio_), 0);
    esp_rom_delay_us(1);
  }
  // 25th pulse selects Channel A, Gain = 128
  gpio_set_level(static_cast<gpio_num_t>(sck_gpio_), 1);
  esp_rom_delay_us(1);
  gpio_set_level(static_cast<gpio_num_t>(sck_gpio_), 0);
  portEXIT_CRITICAL(&g_hx711_mux);

  // Sign-extend 24-bit two's complement to 32-bit signed
  if (raw & 0x00800000U) {
    raw |= 0xFF000000U;
  }
  out_counts = static_cast<int32_t>(raw);
  return true;
}

void Hx711Driver::power_down() {
  gpio_set_level(static_cast<gpio_num_t>(sck_gpio_), 1);
  esp_rom_delay_us(80);
}

void Hx711Driver::wake_up() {
  gpio_set_level(static_cast<gpio_num_t>(sck_gpio_), 0);
}

}  // namespace brewflow
