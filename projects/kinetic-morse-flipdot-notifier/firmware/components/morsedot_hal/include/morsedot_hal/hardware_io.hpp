#pragma once

#include <cstdint>

#include "esp_err.h"

namespace morsedot_hal {

struct ButtonEvents {
  bool mute_pressed = false;
  bool test_pressed = false;
};

class HardwareIo {
 public:
  esp_err_t init();
  ButtonEvents poll_buttons();
  void set_buzzer_freq(uint16_t freq_hz);
  void set_status_led(bool on);

 private:
  bool prev_mute_low_ = false;
  bool prev_test_low_ = false;
};

}  // namespace morsedot_hal
