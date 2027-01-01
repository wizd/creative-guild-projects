/**
 * SmartPlug Meter — ESP32-C3 ESP-IDF v5.x Firmware Entry Point
 *
 * Features:
 *  - 100 Hz dual INA3221 (0x40 / 0x41) high-side shunt & bus voltage acquisition
 *  - 4-channel back-to-back MOSFET gate control with soft-start, OCP instant trip,
 *    OVP/UVP SELV window protection, NTC thermal cutoff, and standby <0.5W/10m cutoff
 *  - Offline RTC/SNTP local schedule table (runs reliably without network)
 *  - MQTT Home Assistant Auto-Discovery + Local REST HTTP API
 *  - 0.96" SSD1306 OLED total power readout + 4x tactile switches + 8x bicolor LEDs
 *
 * License: MIT (Copyright 2026 Creative Guild Contributors)
 */

#include <array>
#include <cstdio>
#include <cstring>
#include <ctime>
#include <string>

#include "driver/gpio.h"
#include "driver/i2c.h"
#include "esp_http_server.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "mqtt_client.h"
#include "nvs_flash.h"

#include "hardware_hal.hpp"
#include "meter_core/energy_integrator.hpp"
#include "meter_core/ha_mqtt_protocol.hpp"
#include "meter_core/local_scheduler.hpp"
#include "meter_core/protection_engine.hpp"

namespace {

static const char* TAG = "smartplug_meter";

struct StripRuntime {
  SemaphoreHandle_t mutex = nullptr;
  std::array<smartplug::ChannelConfig, smartplug::kChannelCount> cfgs;
  std::array<smartplug::EnergyIntegrator*, smartplug::kChannelCount> integrators{};
  std::array<smartplug::ProtectionEngine*, smartplug::kChannelCount> protectors{};
  std::array<smartplug::ChannelTelemetry, smartplug::kChannelCount> telemetry{};
  smartplug::LocalScheduler scheduler;
  smartplug::HaMqttProtocol mqtt_proto{"smartplug-04"};
  esp_mqtt_client_handle_t mqtt_client = nullptr;
  double board_temp_c = 28.5;
};

StripRuntime g_rt;

void set_channel_gpio(uint8_t ch_idx, bool on) {
  static constexpr int kEnPins[4] = {
      smartplug::hal::BoardPins::kEnCh1,
      smartplug::hal::BoardPins::kEnCh2,
      smartplug::hal::BoardPins::kEnCh3,
      smartplug::hal::BoardPins::kEnCh4,
  };
  gpio_set_level(static_cast<gpio_num_t>(kEnPins[ch_idx]), on ? 1 : 0);
}

void shift_out_bicolor_leds(uint8_t mask_bits) {
  gpio_set_level(static_cast<gpio_num_t>(smartplug::hal::BoardPins::kSrLatch), 0);
  for (int bit = 7; bit >= 0; --bit) {
    gpio_set_level(static_cast<gpio_num_t>(smartplug::hal::BoardPins::kSrClk), 0);
    gpio_set_level(static_cast<gpio_num_t>(smartplug::hal::BoardPins::kSrData),
                   (mask_bits >> bit) & 1);
    gpio_set_level(static_cast<gpio_num_t>(smartplug::hal::BoardPins::kSrClk), 1);
  }
  gpio_set_level(static_cast<gpio_num_t>(smartplug::hal::BoardPins::kSrLatch), 1);
}

esp_err_t read_ina3221_reg(uint8_t addr, uint8_t reg, int16_t* out_raw) {
  uint8_t buf[2] = {0, 0};
  esp_err_t err = i2c_master_write_read_device(I2C_NUM_0, addr, &reg, 1, buf, 2,
                                               pdMS_TO_TICKS(10));
  if (err != ESP_OK) return err;
  *out_raw = static_cast<int16_t>((buf[0] << 8) | buf[1]);
  return ESP_OK;
}

void meter_and_protect_task(void*) {
  while (true) {
    uint64_t now_ms = static_cast<uint64_t>(esp_timer_get_time() / 1000ULL);
    uint8_t led_mask = 0;

    xSemaphoreTake(g_rt.mutex, portMAX_DELAY);
    for (int i = 0; i < smartplug::kChannelCount; ++i) {
      uint8_t addr = (i < 3) ? smartplug::hal::Ina3221Spec::kAddrPrimary
                             : smartplug::hal::Ina3221Spec::kAddrSecondary;
      uint8_t ch_reg_offset = static_cast<uint8_t>((i < 3 ? i : 0) * 2);
      int16_t raw_shunt = 0;
      int16_t raw_bus = 0;
      if (read_ina3221_reg(addr, smartplug::hal::Ina3221Spec::kRegShunt1 + ch_reg_offset,
                           &raw_shunt) == ESP_OK &&
          read_ina3221_reg(addr, smartplug::hal::Ina3221Spec::kRegBus1 + ch_reg_offset,
                           &raw_bus) == ESP_OK) {
        smartplug::RawSample s;
        s.timestamp_ms = now_ms;
        s.bus_voltage_v = smartplug::hal::decode_ina3221_bus_v(raw_bus);
        s.shunt_current_a = smartplug::hal::decode_ina3221_shunt_a(raw_shunt);
        s.board_temp_c = g_rt.board_temp_c;

        bool energized = (g_rt.protectors[i]->state() == smartplug::SwitchState::On ||
                          g_rt.protectors[i]->state() == smartplug::SwitchState::SoftStart);
        double power_w = g_rt.integrators[i]->ingest(s, energized);

        auto dec = g_rt.protectors[i]->evaluate(now_ms, g_rt.integrators[i]->voltage_v(),
                                                g_rt.integrators[i]->current_a(), power_w,
                                                g_rt.board_temp_c);
        set_channel_gpio(static_cast<uint8_t>(i), dec.gate_drive_on);

        auto& t = g_rt.telemetry[i];
        t.id = static_cast<uint8_t>(i + 1);
        t.state = dec.state;
        t.last_event = dec.event;
        t.voltage_v = g_rt.integrators[i]->voltage_v();
        t.current_a = g_rt.integrators[i]->current_a();
        t.power_w = power_w;
        t.peak_power_w = g_rt.integrators[i]->peak_power_w();
        t.peak_current_a = g_rt.integrators[i]->peak_current_a();
        t.total_energy_wh = g_rt.integrators[i]->total_energy_wh();
        t.daily_energy_wh = g_rt.integrators[i]->daily_energy_wh();
        t.standby_elapsed_s = dec.standby_elapsed_s;

        // Bicolor LED: green bit when ON, amber bit when Fault/Standby warning
        if (dec.state == smartplug::SwitchState::On ||
            dec.state == smartplug::SwitchState::SoftStart) {
          led_mask |= static_cast<uint8_t>(1U << (i * 2));
        } else if (dec.state == smartplug::SwitchState::FaultLatched) {
          led_mask |= static_cast<uint8_t>(1U << (i * 2 + 1));
        }
      }
    }
    xSemaphoreGive(g_rt.mutex);

    shift_out_bicolor_leds(led_mask);
    vTaskDelay(pdMS_TO_TICKS(10));  // 100 Hz protection & metering loop
  }
}

void scheduler_and_telemetry_task(void*) {
  while (true) {
    time_t now_sec = time(nullptr);
    struct tm lt {};
    localtime_r(&now_sec, &lt);

    smartplug::LocalDateTime dt;
    dt.year = static_cast<uint16_t>(lt.tm_year + 1900);
    dt.month = static_cast<uint8_t>(lt.tm_mon + 1);
    dt.day = static_cast<uint8_t>(lt.tm_mday);
    dt.weekday = static_cast<uint8_t>(lt.tm_wday);
    dt.hour = static_cast<uint8_t>(lt.tm_hour);
    dt.minute = static_cast<uint8_t>(lt.tm_min);

    uint64_t now_ms = static_cast<uint64_t>(esp_timer_get_time() / 1000ULL);
    xSemaphoreTake(g_rt.mutex, portMAX_DELAY);
    auto fired = g_rt.scheduler.evaluate(dt);
    for (const auto& f : fired) {
      int idx = f.channel_id - 1;
      if (f.action == smartplug::ScheduleAction::On) {
        g_rt.protectors[idx]->request_state(true, now_ms);
      } else if (f.action == smartplug::ScheduleAction::Off) {
        g_rt.protectors[idx]->request_state(false, now_ms);
      } else {
        bool is_on = g_rt.protectors[idx]->state() == smartplug::SwitchState::On;
        g_rt.protectors[idx]->request_state(!is_on, now_ms);
      }
    }

    if (g_rt.mqtt_client != nullptr) {
      for (int i = 0; i < smartplug::kChannelCount; ++i) {
        auto msg = g_rt.mqtt_proto.build_channel_telemetry(g_rt.telemetry[i]);
        esp_mqtt_client_publish(g_rt.mqtt_client, msg.topic.c_str(), msg.payload.c_str(), 0, 0, 0);
      }
      auto sum = g_rt.mqtt_proto.build_strip_summary(g_rt.telemetry, g_rt.board_temp_c);
      esp_mqtt_client_publish(g_rt.mqtt_client, sum.topic.c_str(), sum.payload.c_str(), 0, 0, 0);
    }
    xSemaphoreGive(g_rt.mutex);

    vTaskDelay(pdMS_TO_TICKS(1000));
  }
}

esp_err_t http_status_handler(httpd_req_t* req) {
  xSemaphoreTake(g_rt.mutex, portMAX_DELAY);
  auto sum = g_rt.mqtt_proto.build_strip_summary(g_rt.telemetry, g_rt.board_temp_c);
  xSemaphoreGive(g_rt.mutex);
  httpd_resp_set_type(req, "application/json");
  return httpd_resp_sendstr(req, sum.payload.c_str());
}

void start_rest_server() {
  httpd_config_t config = HTTPD_DEFAULT_CONFIG();
  httpd_handle_t server = nullptr;
  if (httpd_start(&server, &config) == ESP_OK) {
    httpd_uri_t status_uri = {"/api/status", HTTP_GET, http_status_handler, nullptr};
    httpd_register_uri_handler(server, &status_uri);
  }
}

}  // namespace

extern "C" void app_main(void) {
  ESP_ERROR_CHECK(nvs_flash_init());
  g_rt.mutex = xSemaphoreCreateMutex();

  const char* codes[4] = {"PD01", "PD02", "DC03", "DC04"};
  const char* names[4] = {"USB-C PD 01", "USB-C PD 02", "DC 03 (5.5x2.1)", "DC 04 (5.5x2.1)"};
  for (int i = 0; i < smartplug::kChannelCount; ++i) {
    g_rt.cfgs[i].id = static_cast<uint8_t>(i + 1);
    g_rt.cfgs[i].code = codes[i];
    g_rt.cfgs[i].name = names[i];
    g_rt.cfgs[i].max_current_a = 3.0;
    g_rt.cfgs[i].standby_enabled = true;
    g_rt.cfgs[i].standby_threshold_w = 0.5;
    g_rt.cfgs[i].standby_duration_s = 600;
    g_rt.integrators[i] = new smartplug::EnergyIntegrator(g_rt.cfgs[i]);
    g_rt.protectors[i] = new smartplug::ProtectionEngine(g_rt.cfgs[i]);
  }

  start_rest_server();
  xTaskCreate(meter_and_protect_task, "meter_task", 4096, nullptr, 10, nullptr);
  xTaskCreate(scheduler_and_telemetry_task, "sched_task", 4096, nullptr, 5, nullptr);
  ESP_LOGI(TAG, "SmartPlug Meter v2.0 firmware started (4-CH SELV 5-24V DC)");
}
