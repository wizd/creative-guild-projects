#include "morsedot_hal/pca9685_driver.hpp"

#include "driver/gpio.h"
#include "driver/i2c.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "morsedot/pca9685_math.hpp"
#include "morsedot_hal/board_pins.hpp"

namespace morsedot_hal {

namespace {
constexpr uint8_t kRegMode1 = 0x00;
constexpr uint8_t kRegMode2 = 0x01;
constexpr uint8_t kRegLed0OnL = 0x06;
constexpr uint8_t kRegPrescale = 0xFE;
constexpr i2c_port_t kI2cPort = I2C_NUM_0;
}  // namespace

esp_err_t Pca9685Driver::init() {
  gpio_config_t io_conf{};
  io_conf.pin_bit_mask = (1ULL << kPinServoPwrEn) | (1ULL << kPinPcaOe);
  io_conf.mode = GPIO_MODE_OUTPUT;
  io_conf.pull_down_en = GPIO_PULLDOWN_DISABLE;
  io_conf.pull_up_en = GPIO_PULLUP_DISABLE;
  ESP_ERROR_CHECK(gpio_config(&io_conf));

  // Keep servo power OFF and PCA9685 OE# disabled (high) during initialization
  gpio_set_level(static_cast<gpio_num_t>(kPinServoPwrEn), 0);
  gpio_set_level(static_cast<gpio_num_t>(kPinPcaOe), 1);

  i2c_config_t conf{};
  conf.mode = I2C_MODE_MASTER;
  conf.sda_io_num = static_cast<gpio_num_t>(kPinI2cSda);
  conf.scl_io_num = static_cast<gpio_num_t>(kPinI2cScl);
  conf.sda_pullup_en = GPIO_PULLUP_ENABLE;
  conf.scl_pullup_en = GPIO_PULLUP_ENABLE;
  conf.master.clk_speed = kI2cFreqHz;
  ESP_ERROR_CHECK(i2c_param_config(kI2cPort, &conf));
  ESP_ERROR_CHECK(i2c_driver_install(kI2cPort, conf.mode, 0, 0, 0));

  // Sleep to configure 50 Hz servo prescaler
  uint8_t prescale = morsedot::pca9685_prescale(morsedot::kPca9685OscHz, morsedot::kServoPwmFreqHz);
  esp_err_t err = write_reg(kRegMode1, 0x10);  // SLEEP=1
  if (err != ESP_OK) return err;
  err = write_reg(kRegPrescale, prescale);
  if (err != ESP_OK) return err;
  err = write_reg(kRegMode2, 0x04);  // OUTDRV=1 (totem pole)
  if (err != ESP_OK) return err;
  err = write_reg(kRegMode1, 0x20);  // AI=1 (auto-increment), SLEEP=0
  if (err != ESP_OK) return err;
  vTaskDelay(pdMS_TO_TICKS(2));
  return write_reg(kRegMode1, 0xA0);  // RESTART=1, AI=1
}

esp_err_t Pca9685Driver::set_output_enable(bool enable) {
  return gpio_set_level(static_cast<gpio_num_t>(kPinPcaOe), enable ? 0 : 1);
}

esp_err_t Pca9685Driver::set_servo_power(bool enable) {
  return gpio_set_level(static_cast<gpio_num_t>(kPinServoPwrEn), enable ? 1 : 0);
}

esp_err_t Pca9685Driver::write_dot_angles(
    const std::array<float, morsedot::kNumDots>& angles_deg,
    const std::array<morsedot::ServoCal, morsedot::kNumDots>& cal) {
  for (uint8_t ch = 0; ch < morsedot::kNumDots; ++ch) {
    uint16_t ticks = morsedot::angle_to_pca_ticks(angles_deg[ch], cal[ch]);
    esp_err_t err = write_channel_ticks(ch, ticks);
    if (err != ESP_OK) return err;
  }
  return ESP_OK;
}

esp_err_t Pca9685Driver::write_reg(uint8_t reg, uint8_t val) {
  uint8_t buf[2] = {reg, val};
  return i2c_master_write_to_device(kI2cPort, kPca9685I2cAddr, buf, sizeof(buf), pdMS_TO_TICKS(50));
}

esp_err_t Pca9685Driver::write_channel_ticks(uint8_t channel, uint16_t off_ticks) {
  uint8_t reg = static_cast<uint8_t>(kRegLed0OnL + 4U * channel);
  uint8_t buf[5] = {
      reg,
      0x00,
      0x00,
      static_cast<uint8_t>(off_ticks & 0xFF),
      static_cast<uint8_t>((off_ticks >> 8) & 0x0F),
  };
  return i2c_master_write_to_device(kI2cPort, kPca9685I2cAddr, buf, sizeof(buf), pdMS_TO_TICKS(50));
}

}  // namespace morsedot_hal
