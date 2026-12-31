#pragma once

#include <cstdint>

#include "brewflow/types.hpp"

namespace brewflow {

class OledSsd1306 {
 public:
  OledSsd1306(int sda_gpio, int scl_gpio, int res_gpio, uint8_t i2c_addr = 0x3C);
  bool init();
  void render(const TelemetrySample& sample, bool ble_connected, bool ws_connected);

 private:
  bool send_cmd(uint8_t cmd);
  bool flush();
  void clear();
  void draw_char_5x7(int x, int y, char ch, int scale);
  void draw_text(int x, int y, const char* text, int scale);

  int sda_gpio_;
  int scl_gpio_;
  int res_gpio_;
  uint8_t i2c_addr_;
  uint8_t fb_[128 * 8]{};
};

}  // namespace brewflow
