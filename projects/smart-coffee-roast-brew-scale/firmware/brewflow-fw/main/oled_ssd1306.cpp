#include "oled_ssd1306.hpp"

#include <cstdio>
#include <cstring>

#include "driver/gpio.h"
#include "driver/i2c.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

namespace brewflow {

namespace {
// Minimal crisp 5x7 font subset for digits, units, timer and status indicators
constexpr uint8_t kGlyphSpace[5] = {0x00, 0x00, 0x00, 0x00, 0x00};
const uint8_t* lookup_glyph(char c) {
  static constexpr uint8_t kDigits[10][5] = {
      {0x3E, 0x51, 0x49, 0x45, 0x3E},  // 0
      {0x00, 0x42, 0x7F, 0x40, 0x00},  // 1
      {0x42, 0x61, 0x51, 0x49, 0x46},  // 2
      {0x21, 0x41, 0x45, 0x4B, 0x31},  // 3
      {0x18, 0x14, 0x12, 0x7F, 0x10},  // 4
      {0x27, 0x45, 0x45, 0x45, 0x39},  // 5
      {0x3C, 0x4A, 0x49, 0x49, 0x30},  // 6
      {0x01, 0x71, 0x09, 0x05, 0x03},  // 7
      {0x36, 0x49, 0x49, 0x49, 0x36},  // 8
      {0x06, 0x49, 0x49, 0x29, 0x1E},  // 9
  };
  static constexpr uint8_t kDot[5] = {0x00, 0x60, 0x60, 0x00, 0x00};
  static constexpr uint8_t kColon[5] = {0x00, 0x36, 0x36, 0x00, 0x00};
  static constexpr uint8_t kMinus[5] = {0x08, 0x08, 0x08, 0x08, 0x08};
  static constexpr uint8_t kSlash[5] = {0x20, 0x10, 0x08, 0x04, 0x02};
  static constexpr uint8_t kG[5] = {0x0C, 0x52, 0x52, 0x52, 0x3E};
  static constexpr uint8_t kS[5] = {0x48, 0x54, 0x54, 0x54, 0x20};
  static constexpr uint8_t kB[5] = {0x7F, 0x49, 0x49, 0x49, 0x36};
  static constexpr uint8_t kW[5] = {0x3F, 0x40, 0x38, 0x40, 0x3F};
  static constexpr uint8_t kPct[5] = {0x23, 0x13, 0x08, 0x64, 0x62};

  if (c >= '0' && c <= '9') return kDigits[c - '0'];
  switch (c) {
    case '.': return kDot;
    case ':': return kColon;
    case '-': return kMinus;
    case '/': return kSlash;
    case 'g': return kG;
    case 's': return kS;
    case 'B': return kB;
    case 'W': return kW;
    case '%': return kPct;
    default: return kGlyphSpace;
  }
}
}  // namespace

OledSsd1306::OledSsd1306(int sda_gpio, int scl_gpio, int res_gpio, uint8_t i2c_addr)
    : sda_gpio_(sda_gpio), scl_gpio_(scl_gpio), res_gpio_(res_gpio), i2c_addr_(i2c_addr) {}

bool OledSsd1306::send_cmd(uint8_t cmd) {
  uint8_t buf[2] = {0x00, cmd};
  return i2c_master_write_to_device(I2C_NUM_0, i2c_addr_, buf, sizeof(buf), pdMS_TO_TICKS(50)) == ESP_OK;
}

bool OledSsd1306::init() {
  gpio_set_direction(static_cast<gpio_num_t>(res_gpio_), GPIO_MODE_OUTPUT);
  gpio_set_level(static_cast<gpio_num_t>(res_gpio_), 0);
  vTaskDelay(pdMS_TO_TICKS(10));
  gpio_set_level(static_cast<gpio_num_t>(res_gpio_), 1);
  vTaskDelay(pdMS_TO_TICKS(10));

  i2c_config_t conf{};
  conf.mode = I2C_MODE_MASTER;
  conf.sda_io_num = sda_gpio_;
  conf.scl_io_num = scl_gpio_;
  conf.sda_pullup_en = GPIO_PULLUP_ENABLE;
  conf.scl_pullup_en = GPIO_PULLUP_ENABLE;
  conf.master.clk_speed = 400000;
  i2c_param_config(I2C_NUM_0, &conf);
  i2c_driver_install(I2C_NUM_0, conf.mode, 0, 0, 0);

  // SSD1306 128x64 bare FPC charge-pump initialization sequence
  const uint8_t init_seq[] = {
      0xAE, 0xD5, 0x80, 0xA8, 0x3F, 0xD3, 0x00, 0x40,
      0x8D, 0x14, 0x20, 0x00, 0xA1, 0xC8, 0xDA, 0x12,
      0x81, 0xCF, 0xD9, 0xF1, 0xDB, 0x40, 0xA4, 0xA6, 0xAF,
  };
  for (uint8_t c : init_seq) {
    if (!send_cmd(c)) return false;
  }
  clear();
  return flush();
}

void OledSsd1306::clear() {
  std::memset(fb_, 0, sizeof(fb_));
}

void OledSsd1306::draw_char_5x7(int x, int y, char ch, int scale) {
  const uint8_t* g = lookup_glyph(ch);
  for (int col = 0; col < 5; ++col) {
    for (int row = 0; row < 7; ++row) {
      if (g[col] & (1U << row)) {
        for (int sx = 0; sx < scale; ++sx) {
          for (int sy = 0; sy < scale; ++sy) {
            const int px = x + col * scale + sx;
            const int py = y + row * scale + sy;
            if (px >= 0 && px < 128 && py >= 0 && py < 64) {
              fb_[px + (py / 8) * 128] |= static_cast<uint8_t>(1U << (py % 8));
            }
          }
        }
      }
    }
  }
}

void OledSsd1306::draw_text(int x, int y, const char* text, int scale) {
  int cx = x;
  while (*text) {
    draw_char_5x7(cx, y, *text, scale);
    cx += 6 * scale;
    ++text;
  }
}

bool OledSsd1306::flush() {
  send_cmd(0x21);
  send_cmd(0x00);
  send_cmd(0x7F);
  send_cmd(0x22);
  send_cmd(0x00);
  send_cmd(0x07);
  uint8_t chunk[129];
  chunk[0] = 0x40;
  for (int page = 0; page < 8; ++page) {
    std::memcpy(chunk + 1, fb_ + page * 128, 128);
    if (i2c_master_write_to_device(I2C_NUM_0, i2c_addr_, chunk, sizeof(chunk), pdMS_TO_TICKS(50)) != ESP_OK) {
      return false;
    }
  }
  return true;
}

void OledSsd1306::render(const TelemetrySample& sample, bool ble_connected, bool ws_connected) {
  clear();

  // Top status strip: BLE / WiFi flags & Battery %
  char status_line[24];
  std::snprintf(status_line, sizeof(status_line), "%c %c      %3u%%",
                ble_connected ? 'B' : ' ', ws_connected ? 'W' : ' ',
                static_cast<unsigned>(sample.battery_pct));
  draw_text(4, 2, status_line, 1);

  // Hero weight line (matches Phase 1 fascia look: "285.2g")
  char weight_line[24];
  std::snprintf(weight_line, sizeof(weight_line), "%6.1fg", sample.display_weight_g);
  draw_text(8, 18, weight_line, 2);

  // Bottom bar: Timer MM:SS + Flow rate X.X g/s
  const uint32_t total_sec = sample.timer_ms / 1000U;
  char bottom_line[28];
  std::snprintf(bottom_line, sizeof(bottom_line), "%02u:%02u   %4.1fg/s",
                static_cast<unsigned>(total_sec / 60U),
                static_cast<unsigned>(total_sec % 60U),
                sample.flow_rate_gps);
  draw_text(10, 48, bottom_line, 1);

  flush();
}

}  // namespace brewflow
