#pragma once

#include <array>
#include <cstdint>

#include "esp_err.h"
#include "morsedot/types.hpp"

namespace morsedot_hal {

class Pca9685Driver {
 public:
  esp_err_t init();
  esp_err_t set_output_enable(bool enable);
  esp_err_t set_servo_power(bool enable);
  esp_err_t write_dot_angles(const std::array<float, morsedot::kNumDots>& angles_deg,
                             const std::array<morsedot::ServoCal, morsedot::kNumDots>& cal);

 private:
  esp_err_t write_reg(uint8_t reg, uint8_t val);
  esp_err_t write_channel_ticks(uint8_t channel, uint16_t off_ticks);
};

}  // namespace morsedot_hal
