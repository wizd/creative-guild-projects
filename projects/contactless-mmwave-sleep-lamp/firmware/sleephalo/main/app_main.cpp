/**
 * SleepHalo Phase 2 — ESP32-C3 Local-First Privacy Bedside Lamp Firmware
 *
 * Pinout strictly matched to hardware/kicad/mainboard/sleephalo_main.kicad_sch:
 *   GPIO0  -> ADC_NTC_MAIN (RT1 10k B3950)
 *   GPIO1  -> ADC_NTC_RING (J5 external RT2 on aluminum LED spreader)
 *   GPIO2  -> PWM_CH1_AMBER (1800K, U3 CN5711 400mA, 25kHz 10-bit LEDC)
 *   GPIO3  -> PWM_CH2_WARM  (4000K, U4 CN5711 500mA, 25kHz 10-bit LEDC)
 *   GPIO4  -> RADAR_OUT     (J2 hardware presence line)
 *   GPIO5  -> TOUCH_IN      (U8 TTP223-BA6 capacitive touch, active high)
 *   GPIO6  -> PWM_CH3_R     (U5 CN5711 200mA)
 *   GPIO7  -> PWM_CH4_G     (U6 CN5711 150mA)
 *   GPIO8  -> PWM_CH5_B     (U7 CN5711 120mA)
 *   GPIO20 -> UART1 RX      (J2 RADAR_TX)
 *   GPIO21 -> UART1 TX      (J2 RADAR_RX)
 *
 * Privacy guarantee: NO cloud endpoints, NO telemetry, NO camera/mic.
 */

#include <cmath>
#include <cstdio>
#include <cstring>
#include <ctime>
#include <string>
#include <vector>

#include "driver/gpio.h"
#include "driver/ledc.h"
#include "driver/uart.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_http_server.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "nvs_flash.h"

#include "circadian_led.hpp"
#include "mmwave_parser.hpp"
#include "sleep_engine.hpp"
#include "touch_ctrl.hpp"

using namespace sleephalo;

namespace {

constexpr const char* kTag = "sleephalo";

// Hardware GPIO assignments matching sleephalo_main.kicad_sch
constexpr gpio_num_t kPinPwmAmber = GPIO_NUM_2;
constexpr gpio_num_t kPinPwmWarm = GPIO_NUM_3;
constexpr gpio_num_t kPinRadarOut = GPIO_NUM_4;
constexpr gpio_num_t kPinTouchIn = GPIO_NUM_5;
constexpr gpio_num_t kPinPwmR = GPIO_NUM_6;
constexpr gpio_num_t kPinPwmG = GPIO_NUM_7;
constexpr gpio_num_t kPinPwmB = GPIO_NUM_8;
constexpr gpio_num_t kPinRadarRx = GPIO_NUM_20;
constexpr gpio_num_t kPinRadarTx = GPIO_NUM_21;

constexpr uint32_t kPwmFreqHz = 25000;  // 25 kHz flicker-free (above acoustic & camera flicker bands)

struct DeviceContext {
  SemaphoreHandle_t lock = nullptr;
  RadarType radar_type = RadarType::LD2410B_24GHZ;
  LampMode mode = LampMode::NIGHT_GUARD;
  float manual_brightness = 0.45f;
  uint16_t manual_cct = 1950;
  float breathing_elapsed_sec = 0.0f;
  float nightlight_active_sec = 0.0f;
  float ntc_main_c = 28.0f;
  float ntc_ring_c = 31.0f;

  BreathingConfig breath_cfg{};
  SunriseConfig sunrise_cfg{};
  NightlightConfig nightlight_cfg{};
  SleepConfig sleep_cfg{};

  Ld2410bParser ld_parser{};
  Mr60bha1Parser mr_parser{};
  SleepEngine sleep_engine{};
  TouchController touch{};
  RadarFrame latest_radar{};
  LedPwmOutput latest_pwm{};
};

DeviceContext g_ctx;
adc_oneshot_unit_handle_t g_adc = nullptr;

float ntc_raw_to_celsius(int adc_raw) {
  // 10k pull-up + 10k B3950 NTC to GND (12-bit ADC)
  if (adc_raw <= 10 || adc_raw >= 4085) return 25.0f;
  float r_ntc = 10000.0f * static_cast<float>(adc_raw) / (4095.0f - static_cast<float>(adc_raw));
  float inv_t = (1.0f / 298.15f) + (std::log(r_ntc / 10000.0f) / 3950.0f);
  return (1.0f / inv_t) - 273.15f;
}

void init_ledc_25khz() {
  ledc_timer_config_t timer_cfg{};
  timer_cfg.speed_mode = LEDC_LOW_SPEED_MODE;
  timer_cfg.duty_resolution = LEDC_TIMER_10_BIT;
  timer_cfg.timer_num = LEDC_TIMER_0;
  timer_cfg.freq_hz = kPwmFreqHz;
  timer_cfg.clk_cfg = LEDC_AUTO_CLK;
  ESP_ERROR_CHECK(ledc_timer_config(&timer_cfg));

  const gpio_num_t pins[5] = {kPinPwmAmber, kPinPwmWarm, kPinPwmR, kPinPwmG, kPinPwmB};
  for (int ch = 0; ch < 5; ++ch) {
    ledc_channel_config_t ch_cfg{};
    ch_cfg.gpio_num = pins[ch];
    ch_cfg.speed_mode = LEDC_LOW_SPEED_MODE;
    ch_cfg.channel = static_cast<ledc_channel_t>(ch);
    ch_cfg.timer_sel = LEDC_TIMER_0;
    ch_cfg.duty = 0;
    ch_cfg.hpoint = 0;
    ESP_ERROR_CHECK(ledc_channel_config(&ch_cfg));
  }
}

void apply_pwm_hw(const LedPwmOutput& pwm) {
  const uint16_t duties[5] = {pwm.pwm_amber, pwm.pwm_warm, pwm.pwm_r, pwm.pwm_g, pwm.pwm_b};
  for (int ch = 0; ch < 5; ++ch) {
    ledc_set_duty(LEDC_LOW_SPEED_MODE, static_cast<ledc_channel_t>(ch), duties[ch]);
    ledc_update_duty(LEDC_LOW_SPEED_MODE, static_cast<ledc_channel_t>(ch));
  }
}

void init_radar_uart(RadarType type) {
  uart_config_t ucfg{};
  ucfg.baud_rate = (type == RadarType::LD2410B_24GHZ) ? 256000 : 115200;
  ucfg.data_bits = UART_DATA_8_BITS;
  ucfg.parity = UART_PARITY_DISABLE;
  ucfg.stop_bits = UART_STOP_BITS_1;
  ucfg.flow_ctrl = UART_HW_FLOWCTRL_DISABLE;
  ucfg.source_clk = UART_SCLK_DEFAULT;
  ESP_ERROR_CHECK(uart_driver_install(UART_NUM_1, 1024, 0, 0, nullptr, 0));
  ESP_ERROR_CHECK(uart_param_config(UART_NUM_1, &ucfg));
  ESP_ERROR_CHECK(uart_set_pin(UART_NUM_1, kPinRadarTx, kPinRadarRx, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE));
}

esp_err_t api_status_handler(httpd_req_t* req) {
  char buf[512];
  xSemaphoreTake(g_ctx.lock, portMAX_DELAY);
  int n = std::snprintf(
      buf, sizeof(buf),
      "{\"privacy\":{\"local_only\":true,\"cloud_uploads\":0,\"has_camera\":false},"
      "\"radar_model\":\"%s\",\"mode\":%u,\"stage\":\"%s\",\"in_bed\":%s,"
      "\"nightlight\":%s,\"ntc_main_c\":%.1f,\"ntc_ring_c\":%.1f,"
      "\"led_ma\":%.1f,\"led_w\":%.2f,\"thermal_derated\":%s,\"thermal_cutoff\":%s}",
      g_ctx.radar_type == RadarType::MR60BHA1_60GHZ ? "MR60BHA1" : "HLK-LD2410B",
      static_cast<unsigned>(g_ctx.mode),
      sleep_stage_name(g_ctx.sleep_engine.live().stage),
      g_ctx.sleep_engine.live().in_bed ? "true" : "false",
      g_ctx.sleep_engine.live().nightlight_requested ? "true" : "false",
      g_ctx.ntc_main_c, g_ctx.ntc_ring_c,
      g_ctx.latest_pwm.estimated_ma, g_ctx.latest_pwm.estimated_watts,
      g_ctx.latest_pwm.thermal_derated ? "true" : "false",
      g_ctx.latest_pwm.thermal_cutoff ? "true" : "false");
  xSemaphoreGive(g_ctx.lock);
  httpd_resp_set_type(req, "application/json");
  return httpd_resp_send(req, buf, n);
}

esp_err_t api_last_night_handler(httpd_req_t* req) {
  xSemaphoreTake(g_ctx.lock, portMAX_DELAY);
  std::string json = g_ctx.sleep_engine.export_last_night_json(g_ctx.radar_type);
  xSemaphoreGive(g_ctx.lock);
  httpd_resp_set_type(req, "application/json");
  return httpd_resp_send(req, json.c_str(), static_cast<ssize_t>(json.size()));
}

void start_local_http_server() {
  httpd_config_t config = HTTPD_DEFAULT_CONFIG();
  httpd_handle_t server = nullptr;
  if (httpd_start(&server, &config) == ESP_OK) {
    httpd_uri_t status_uri{"/api/status", HTTP_GET, api_status_handler, nullptr};
    httpd_uri_t night_uri{"/api/sleep/last-night", HTTP_GET, api_last_night_handler, nullptr};
    httpd_register_uri_handler(server, &status_uri);
    httpd_register_uri_handler(server, &night_uri);
    ESP_LOGI(kTag, "Local LAN HTTP API listening (zero cloud telemetry)");
  }
}

void radar_task(void*) {
  uint8_t rx[128];
  std::vector<RadarFrame> frames;
  frames.reserve(8);
  while (true) {
    int len = uart_read_bytes(UART_NUM_1, rx, sizeof(rx), pdMS_TO_TICKS(50));
    if (len > 0) {
      uint32_t now_ms = static_cast<uint32_t>(esp_timer_get_time() / 1000ULL);
      frames.clear();
      xSemaphoreTake(g_ctx.lock, portMAX_DELAY);
      if (g_ctx.radar_type == RadarType::LD2410B_24GHZ) {
        g_ctx.ld_parser.feed(rx, static_cast<size_t>(len), now_ms, frames);
      } else {
        g_ctx.mr_parser.feed(rx, static_cast<size_t>(len), now_ms, frames);
      }
      if (!frames.empty()) g_ctx.latest_radar = frames.back();
      xSemaphoreGive(g_ctx.lock);
    }
  }
}

void control_task(void*) {
  uint32_t last_1hz_ms = 0;
  while (true) {
    uint32_t now_ms = static_cast<uint32_t>(esp_timer_get_time() / 1000ULL);
    bool touch_raw = gpio_get_level(kPinTouchIn) != 0;

    xSemaphoreTake(g_ctx.lock, portMAX_DELAY);

    // 1. Touch gesture processing (20 Hz)
    TouchEvent tev = g_ctx.touch.update(touch_raw, now_ms, g_ctx.manual_brightness);
    if (tev == TouchEvent::SINGLE_TAP) {
      g_ctx.mode = (g_ctx.mode == LampMode::OFF || g_ctx.mode == LampMode::NIGHT_GUARD)
                       ? LampMode::AMBER_MANUAL
                       : LampMode::NIGHT_GUARD;
    } else if (tev == TouchEvent::DOUBLE_TAP) {
      if (g_ctx.mode == LampMode::BREATHING_478) {
        g_ctx.mode = LampMode::NIGHT_GUARD;
      } else {
        g_ctx.mode = LampMode::BREATHING_478;
        g_ctx.breathing_elapsed_sec = 0.0f;
      }
    } else if (tev == TouchEvent::LONG_HOLD_DIM) {
      g_ctx.mode = LampMode::AMBER_MANUAL;
    }

    // 2. 1 Hz sleep engine & NTC thermal polling
    if (now_ms - last_1hz_ms >= 1000) {
      last_1hz_ms = now_ms;
      int raw0 = 0, raw1 = 0;
      if (g_adc) {
        adc_oneshot_read(g_adc, ADC_CHANNEL_0, &raw0);
        adc_oneshot_read(g_adc, ADC_CHANNEL_1, &raw1);
        g_ctx.ntc_main_c = ntc_raw_to_celsius(raw0);
        g_ctx.ntc_ring_c = ntc_raw_to_celsius(raw1);
      }

      std::time_t now_t = std::time(nullptr);
      std::tm local_tm{};
      localtime_r(&now_t, &local_tm);
      uint16_t mod = static_cast<uint16_t>(local_tm.tm_hour * 60 + local_tm.tm_min);

      g_ctx.sleep_engine.step_1hz(g_ctx.latest_radar, mod);

      // Check sunrise alarm trigger window
      if (g_ctx.sunrise_cfg.enabled && g_ctx.mode == LampMode::NIGHT_GUARD) {
        int start_min = static_cast<int>(g_ctx.sunrise_cfg.wake_minute_of_day) -
                        static_cast<int>(g_ctx.sunrise_cfg.ramp_minutes);
        if (start_min < 0) start_min += 1440;
        if (static_cast<int>(mod) >= start_min && mod <= g_ctx.sunrise_cfg.wake_minute_of_day) {
          g_ctx.mode = LampMode::SUNRISE_ALARM;
        }
      }
    }

    // 3. Circadian LED synthesis (20 Hz smooth animation)
    LedChannels req{};
    if (g_ctx.mode == LampMode::AMBER_MANUAL) {
      req = compute_manual_cct_frame(g_ctx.manual_brightness, g_ctx.manual_cct);
    } else if (g_ctx.mode == LampMode::BREATHING_478) {
      g_ctx.breathing_elapsed_sec += 0.05f;
      BreathingResult br = compute_breathing_frame(g_ctx.breath_cfg, g_ctx.breathing_elapsed_sec);
      req = br.channels;
      if (br.phase == BreathPhase::COMPLETE) g_ctx.mode = LampMode::NIGHT_GUARD;
    } else if (g_ctx.mode == LampMode::NIGHT_GUARD) {
      if (g_ctx.sleep_engine.live().nightlight_requested) {
        g_ctx.nightlight_active_sec += 0.05f;
        float fade_ratio = 1.0f;
        if (g_ctx.sleep_engine.live().return_fade_remaining_sec > 0) {
          fade_ratio = static_cast<float>(g_ctx.sleep_engine.live().return_fade_remaining_sec) /
                       static_cast<float>(g_ctx.sleep_cfg.nightlight_return_fade_sec);
        }
        req = compute_nightlight_frame(g_ctx.nightlight_cfg, g_ctx.nightlight_active_sec, fade_ratio);
      } else {
        g_ctx.nightlight_active_sec = 0.0f;
      }
    } else if (g_ctx.mode == LampMode::SUNRISE_ALARM) {
      std::time_t now_t = std::time(nullptr);
      std::tm local_tm{};
      localtime_r(&now_t, &local_tm);
      int cur_sec = (local_tm.tm_hour * 60 + local_tm.tm_min) * 60 + local_tm.tm_sec;
      int wake_sec = static_cast<int>(g_ctx.sunrise_cfg.wake_minute_of_day) * 60;
      int ramp_sec = static_cast<int>(g_ctx.sunrise_cfg.ramp_minutes) * 60;
      float prog = ramp_sec > 0 ? static_cast<float>(cur_sec - (wake_sec - ramp_sec)) / static_cast<float>(ramp_sec) : 1.0f;
      req = compute_sunrise_frame(g_ctx.sunrise_cfg, prog);
    }

    float max_temp = std::max(g_ctx.ntc_main_c, g_ctx.ntc_ring_c);
    g_ctx.latest_pwm = apply_thermal_and_power_budget(req, max_temp);
    apply_pwm_hw(g_ctx.latest_pwm);

    xSemaphoreGive(g_ctx.lock);
    vTaskDelay(pdMS_TO_TICKS(50));
  }
}

}  // namespace

extern "C" void app_main(void) {
  ESP_ERROR_CHECK(nvs_flash_init());
  g_ctx.lock = xSemaphoreCreateMutex();

  gpio_config_t in_cfg{};
  in_cfg.pin_bit_mask = (1ULL << kPinTouchIn) | (1ULL << kPinRadarOut);
  in_cfg.mode = GPIO_MODE_INPUT;
  in_cfg.pull_down_en = GPIO_PULLDOWN_ENABLE;
  ESP_ERROR_CHECK(gpio_config(&in_cfg));

  adc_oneshot_unit_init_cfg_t adc_cfg{.unit_id = ADC_UNIT_1, .clk_src = ADC_DIGI_CLK_SRC_DEFAULT, .ulp_mode = ADC_ULP_MODE_DISABLE};
  ESP_ERROR_CHECK(adc_oneshot_new_unit(&adc_cfg, &g_adc));
  adc_oneshot_chan_cfg_t ch_cfg{.atten = ADC_ATTEN_DB_12, .bitwidth = ADC_BITWIDTH_12};
  ESP_ERROR_CHECK(adc_oneshot_config_channel(g_adc, ADC_CHANNEL_0, &ch_cfg));
  ESP_ERROR_CHECK(adc_oneshot_config_channel(g_adc, ADC_CHANNEL_1, &ch_cfg));

  init_ledc_25khz();
  init_radar_uart(g_ctx.radar_type);
  start_local_http_server();

  xTaskCreate(radar_task, "radar_rx", 4096, nullptr, 5, nullptr);
  xTaskCreate(control_task, "lamp_ctrl", 4096, nullptr, 4, nullptr);
  ESP_LOGI(kTag, "SleepHalo local-edge firmware initialized (25kHz PWM, zero cloud)");
}
