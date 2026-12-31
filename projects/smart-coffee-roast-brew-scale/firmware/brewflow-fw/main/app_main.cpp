#include "ble_gatt_server.hpp"
#include "board_pins.hpp"
#include "brewflow/battery_monitor.hpp"
#include "brewflow/brew_fsm.hpp"
#include "hx711_driver.hpp"
#include "oled_ssd1306.hpp"
#include "ws_telemetry.hpp"

#include "driver/gpio.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs_flash.h"

namespace {

constexpr const char* kTag = "brewflow";
// Configure via NVS / menuconfig in production — never hardcode WiFi secrets
constexpr const char* kDefaultWsUri = "ws://brewflow.local:3000/ws";

brewflow::BrewScaleEngine g_engine;
brewflow::BatteryMonitor g_battery;
brewflow::Hx711Driver g_hx711(brewflow::pins::kHx711DoutGpio, brewflow::pins::kHx711SckGpio);
brewflow::OledSsd1306 g_oled(brewflow::pins::kOledSdaGpio, brewflow::pins::kOledSclGpio,
                             brewflow::pins::kOledResGpio, brewflow::pins::kOledI2cAddr);
brewflow::BleGattServer g_ble;
brewflow::WsTelemetryClient g_ws;

uint32_t now_ms() {
  return static_cast<uint32_t>(esp_timer_get_time() / 1000LL);
}

void handle_command(brewflow::CommandAction action) {
  switch (action) {
    case brewflow::CommandAction::TARE:
      g_engine.tare_current();
      break;
    case brewflow::CommandAction::TIMER_TOGGLE:
      g_engine.toggle_timer(now_ms());
      break;
    case brewflow::CommandAction::TIMER_RESET:
      g_engine.reset_timer();
      break;
    case brewflow::CommandAction::ARM_AUTO:
      g_engine.arm_auto_brew();
      break;
    case brewflow::CommandAction::NONE:
      break;
  }
}

void init_touch_and_status_gpios() {
  gpio_config_t in_cfg{};
  in_cfg.pin_bit_mask = (1ULL << brewflow::pins::kTouchTimerGpio) |
                        (1ULL << brewflow::pins::kTouchTareGpio) |
                        (1ULL << brewflow::pins::kChgStatGpio) |
                        (1ULL << brewflow::pins::kVbusDetGpio);
  in_cfg.mode = GPIO_MODE_INPUT;
  in_cfg.pull_up_en = GPIO_PULLUP_ENABLE;
  gpio_config(&in_cfg);

  gpio_set_direction(static_cast<gpio_num_t>(brewflow::pins::kStatusLedGpio), GPIO_MODE_OUTPUT);
  gpio_set_level(static_cast<gpio_num_t>(brewflow::pins::kStatusLedGpio), 1);
}

}  // namespace

extern "C" void app_main(void) {
  ESP_ERROR_CHECK(nvs_flash_init());
  init_touch_and_status_gpios();
  g_hx711.init();
  g_oled.init();
  g_ble.init(handle_command);
  g_ws.init(kDefaultWsUri, "brewflow-01", handle_command);

  adc_oneshot_unit_handle_t adc_handle{};
  adc_oneshot_unit_init_cfg_t adc_cfg = {.unit_id = ADC_UNIT_1};
  adc_oneshot_new_unit(&adc_cfg, &adc_handle);
  adc_oneshot_chan_cfg_t chan_cfg = {.atten = ADC_ATTEN_DB_12, .bitwidth = ADC_BITWIDTH_DEFAULT};
  adc_oneshot_config_channel(adc_handle, ADC_CHANNEL_0, &chan_cfg);

  // Initial zero tare on boot
  int32_t boot_raw = 0;
  if (g_hx711.read_raw(boot_raw, 100)) {
    g_engine.tare(boot_raw);
    g_engine.arm_auto_brew();
  }

  bool prev_timer_touch = false;
  bool prev_tare_touch = false;
  uint32_t last_dispatch_ms = 0;

  ESP_LOGI(kTag, "BrewFlow 80Hz scale loop started");
  while (true) {
    // Poll TTP223 rising edges
    const bool timer_touch = gpio_get_level(static_cast<gpio_num_t>(brewflow::pins::kTouchTimerGpio)) == 1;
    const bool tare_touch = gpio_get_level(static_cast<gpio_num_t>(brewflow::pins::kTouchTareGpio)) == 1;
    if (timer_touch && !prev_timer_touch) {
      g_engine.toggle_timer(now_ms());
    }
    if (tare_touch && !prev_tare_touch) {
      g_engine.tare_current();
      g_engine.arm_auto_brew();
    }
    prev_timer_touch = timer_touch;
    prev_tare_touch = tare_touch;

    // Sample HX711 at 80Hz (~12.5ms cadence)
    int32_t raw_counts = 0;
    if (g_hx711.read_raw(raw_counts, 20)) {
      int adc_raw = 0;
      adc_oneshot_read(adc_handle, ADC_CHANNEL_0, &adc_raw);
      const uint16_t adc_mv = static_cast<uint16_t>((adc_raw * 2500) / 4095);
      g_battery.update_from_adc_mv(adc_mv, 2.0);
      const bool charging = gpio_get_level(static_cast<gpio_num_t>(brewflow::pins::kChgStatGpio)) == 0;

      const uint32_t t = now_ms();
      const auto sample = g_engine.process_sample(raw_counts, t, g_battery.battery_mv(), charging);

      // Dispatch OLED + BLE GATT + WiFi WebSocket at 10Hz
      if (t - last_dispatch_ms >= 100) {
        last_dispatch_ms = t;
        g_oled.render(sample, g_ble.is_connected(), g_ws.is_connected());
        g_ble.notify_telemetry(sample);
        g_ws.publish(sample);
      }
    }
    vTaskDelay(pdMS_TO_TICKS(2));
  }
}
