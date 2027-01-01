// StreamKey LCD — ESP-IDF v5.x Firmware Entry Point (ESP32-S3-WROOM-1-N16R8)
// Native USB-HID (Keyboard + Consumer Control) + USB-CDC/WebUSB RGB565 Icon Receiver
// + 8MB PSRAM Multi-Page Icon Cache + Press Shrink Animation Feedback

#include "board_pins.hpp"
#include "streamkey/anim_renderer.hpp"
#include "streamkey/hid_mapper.hpp"
#include "streamkey/key_state_machine.hpp"
#include "streamkey/protocol.hpp"

#include <array>
#include <cstdint>
#include <cstring>
#include <unordered_map>
#include <vector>

#ifdef ESP_PLATFORM
#include "driver/gpio.h"
#include "driver/ledc.h"
#include "driver/spi_master.h"
#include "esp_heap_caps.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs_flash.h"

namespace {

const char* TAG = "streamkey";

struct IconSlotKey {
  uint8_t folder_page;
  uint8_t key_idx;
  bool operator==(const IconSlotKey& o) const {
    return folder_page == o.folder_page && key_idx == o.key_idx;
  }
};

struct IconSlotHash {
  size_t operator()(const IconSlotKey& k) const {
    return (static_cast<size_t>(k.folder_page) << 8) | k.key_idx;
  }
};

// PSRAM-backed multi-page icon cache (72x72 RGB565 = 10.1 KB per key; 8MB PSRAM holds >700 icons)
std::unordered_map<IconSlotKey, std::vector<uint16_t>, IconSlotHash> g_icon_cache;
std::unordered_map<IconSlotKey, streamkey::KeyAction, IconSlotHash> g_action_map;
streamkey::FolderNavigator g_nav;
streamkey::KeyStateMachine g_fsm;
streamkey::HidMapper g_hid;
streamkey::AnimRenderer g_anim;
streamkey::FrameParser g_parser;
uint8_t g_brightness = 85;

void init_gpio_matrix_and_backlight() {
  for (int r : streamkey::pins::kMatrixRows) {
    gpio_config_t io{};
    io.pin_bit_mask = 1ULL << r;
    io.mode = GPIO_MODE_OUTPUT;
    gpio_config(&io);
    gpio_set_level(static_cast<gpio_num_t>(r), 1);
  }
  for (int c : streamkey::pins::kMatrixCols) {
    gpio_config_t io{};
    io.pin_bit_mask = 1ULL << c;
    io.mode = GPIO_MODE_INPUT;
    io.pull_up_en = GPIO_PULLUP_ENABLE;
    gpio_config(&io);
  }
  for (int p : {streamkey::pins::kPageLeft, streamkey::pins::kPageRight}) {
    gpio_config_t io{};
    io.pin_bit_mask = 1ULL << p;
    io.mode = GPIO_MODE_INPUT;
    io.pull_up_en = GPIO_PULLUP_ENABLE;
    gpio_config(&io);
  }

  // 20 kHz LEDC PWM on GPIO47 driving AO3400A backlight MOSFET
  ledc_timer_config_t tcfg{};
  tcfg.speed_mode = LEDC_LOW_SPEED_MODE;
  tcfg.duty_resolution = LEDC_TIMER_10_BIT;
  tcfg.timer_num = LEDC_TIMER_0;
  tcfg.freq_hz = 20000;
  tcfg.clk_cfg = LEDC_AUTO_CLK;
  ledc_timer_config(&tcfg);

  ledc_channel_config_t ccfg{};
  ccfg.gpio_num = streamkey::pins::kBlPwm;
  ccfg.speed_mode = LEDC_LOW_SPEED_MODE;
  ccfg.channel = LEDC_CHANNEL_0;
  ccfg.timer_sel = LEDC_TIMER_0;
  ccfg.duty = (1023 * g_brightness) / 100;
  ledc_channel_config(&ccfg);
}

uint8_t scan_raw_keys() {
  uint8_t mask = 0;
  for (int r = 0; r < 2; ++r) {
    gpio_set_level(static_cast<gpio_num_t>(streamkey::pins::kMatrixRows[r]), 0);
    esp_rom_delay_us(5);
    for (int c = 0; c < 3; ++c) {
      if (gpio_get_level(static_cast<gpio_num_t>(streamkey::pins::kMatrixCols[c])) == 0) {
        mask |= static_cast<uint8_t>(1u << (r * 3 + c));
      }
    }
    gpio_set_level(static_cast<gpio_num_t>(streamkey::pins::kMatrixRows[r]), 1);
  }
  if (gpio_get_level(static_cast<gpio_num_t>(streamkey::pins::kPageLeft)) == 0) {
    mask |= (1u << streamkey::kKeyPagePrev);
  }
  if (gpio_get_level(static_cast<gpio_num_t>(streamkey::pins::kPageRight)) == 0) {
    mask |= (1u << streamkey::kKeyPageNext);
  }
  return mask;
}

void handle_protocol_frame(const streamkey::Frame& f) {
  switch (f.cmd) {
    case streamkey::Command::SetIconRle565: {
      streamkey::IconPacketHeader hdr{};
      std::vector<uint16_t> pixels;
      if (streamkey::parse_icon_rle_payload(f.payload, hdr, pixels)) {
        g_icon_cache[IconSlotKey{hdr.page_id, hdr.key_idx}] = std::move(pixels);
        ESP_LOGI(TAG, "Cached icon page=%u key=%u (%ux%u)", hdr.page_id, hdr.key_idx, hdr.width, hdr.height);
      }
      break;
    }
    case streamkey::Command::SetPage: {
      if (!f.payload.empty()) {
        g_nav.set_page(f.payload[0]);
      }
      break;
    }
    case streamkey::Command::SetBrightness: {
      if (!f.payload.empty()) {
        g_brightness = f.payload[0] > 100 ? 100 : f.payload[0];
        ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, (1023 * g_brightness) / 100);
        ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0);
      }
      break;
    }
    default:
      break;
  }
}

} // namespace

extern "C" void app_main(void) {
  ESP_ERROR_CHECK(nvs_flash_init());
  init_gpio_matrix_and_backlight();
  g_nav.register_folder(0, "Home", 3);
  ESP_LOGI(TAG, "StreamKey LCD Firmware v2.0 ready (PSRAM free=%u bytes)",
           static_cast<unsigned>(heap_caps_get_free_size(MALLOC_CAP_SPIRAM)));

  std::vector<uint16_t> tile_buf;
  uint32_t last_tick = static_cast<uint32_t>(esp_timer_get_time() / 1000);
  while (true) {
    const uint32_t now_ms = static_cast<uint32_t>(esp_timer_get_time() / 1000);
    const uint32_t dt_ms = now_ms - last_tick;
    last_tick = now_ms;

    const uint8_t raw = scan_raw_keys();
    auto events = g_fsm.update(raw, now_ms, g_nav);
    for (const auto& ev : events) {
      if (ev.key_index < streamkey::kMainKeyCount) {
        const bool down = (ev.type == streamkey::KeyEventType::Press);
        if (ev.type == streamkey::KeyEventType::Press || ev.type == streamkey::KeyEventType::Release) {
          g_anim.set_key_pressed(ev.key_index, down);
          auto it = g_action_map.find(IconSlotKey{ev.active_page_index, ev.key_index});
          if (it != g_action_map.end()) {
            auto out = g_hid.dispatch(it->second, down);
            if (out.nav_enter_folder) g_nav.enter_folder(out.nav_target_folder);
            if (out.nav_go_back) g_nav.go_back();
          }
        }
      }
    }

    const uint8_t dirty = g_anim.tick(dt_ms);
    for (uint8_t k = 0; k < streamkey::kMainKeyCount; ++k) {
      if (dirty & (1u << k)) {
        auto it = g_icon_cache.find(IconSlotKey{g_nav.current_page_index(), k});
        if (it != g_icon_cache.end()) {
          g_anim.render_tile(k, it->second, 0x07FF, tile_buf);
          // SPI DMA blit to display tile_rect(k)
        }
      }
    }
    vTaskDelay(pdMS_TO_TICKS(16)); // ~60 FPS UI loop
  }
}
#endif
