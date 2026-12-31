#include <array>
#include <ctime>
#include <mutex>

#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs_flash.h"

#include "morsedot/scheduler.hpp"
#include "morsedot/webhook_parser.hpp"
#include "morsedot_hal/hardware_io.hpp"
#include "morsedot_hal/http_server.hpp"
#include "morsedot_hal/pca9685_driver.hpp"

namespace {
constexpr const char* kTag = "morsedot";
constexpr uint32_t kTickMs = 20;  // 50 Hz synchronized with PCA9685 servo frame
}  // namespace

extern "C" void app_main(void) {
  esp_err_t ret = nvs_flash_init();
  if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
    ESP_ERROR_CHECK(nvs_flash_erase());
    ESP_ERROR_CHECK(nvs_flash_init());
  }

  morsedot_hal::Pca9685Driver pca;
  morsedot_hal::HardwareIo io;
  ESP_ERROR_CHECK(pca.init());
  ESP_ERROR_CHECK(io.init());

  morsedot::DeviceConfig cfg{};
  morsedot::MorseDotScheduler scheduler(cfg);
  auto rules = morsedot::default_webhook_rules();
  std::mutex lock;

  std::array<morsedot::ServoCal, morsedot::kNumDots> servo_cal{};

  morsedot_hal::ServerContext server_ctx{&scheduler, &rules, &lock};
  morsedot_hal::HttpWebhookServer http_server;
  // Note: Wi-Fi STA/AP provisioning & SNTP init should be started before HTTP bind in production.
  ESP_LOGI(kTag, "MorseDot Phase 2 firmware booted (ESP32-C3 + PCA9685 @ 0x40)");
  (void)http_server.start(&server_ctx, 80);

  // Startup self-check: queue Phase 1 signature UP ("..- .--.") sequence
  {
    std::lock_guard<std::mutex> g(lock);
    scheduler.trigger_test_up();
  }

  while (true) {
    auto buttons = io.poll_buttons();
    morsedot::HardwareOutputs out{};
    {
      std::lock_guard<std::mutex> g(lock);
      if (buttons.mute_pressed) {
        scheduler.toggle_mute();
        ESP_LOGI(kTag, "MUTE toggled -> %s", scheduler.is_muted() ? "ON" : "OFF");
      }
      if (buttons.test_pressed) {
        scheduler.trigger_test_up();
        ESP_LOGI(kTag, "TEST pressed -> queued UP (..- .--.)");
      }

      std::time_t now = std::time(nullptr);
      std::tm local_tm{};
      localtime_r(&now, &local_tm);
      scheduler.set_wall_time(static_cast<uint8_t>(local_tm.tm_hour),
                              static_cast<uint8_t>(local_tm.tm_min));
      out = scheduler.tick(kTickMs);
    }

    pca.set_servo_power(out.servo_power_en);
    pca.set_output_enable(!out.pca_oe_disable);
    if (out.servo_power_en) {
      pca.write_dot_angles(out.dot_angles_deg, servo_cal);
    }
    io.set_buzzer_freq(out.buzzer_freq_hz);
    io.set_status_led(!out.dnd_active);

    vTaskDelay(pdMS_TO_TICKS(kTickMs));
  }
}
