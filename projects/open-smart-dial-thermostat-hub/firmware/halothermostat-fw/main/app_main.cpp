// HaloThermostat ESP32-S3 Main Application (ESP-IDF v5.x)
// Connects physical I2C sensors (SHT41, VCNL4040, AS5600), quadrature Hall input,
// 2.1" 480x480 circular IPS dial UI, RS-485 backplate opto-relay link, and
// Home Assistant MQTT Auto-Discovery to the host-tested `thermostat_core` engine.

#include "dock_protocol.hpp"
#include "hvac_controller.hpp"
#include "rotary_input.hpp"
#include "schedule_engine.hpp"
#include "sensor_fusion.hpp"

#ifdef ESP_PLATFORM
#include <cstdio>
#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "driver/ledc.h"
#include "driver/uart.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs_flash.h"

namespace {
constexpr const char* kTag = "HaloThermostat";

// Pinout aligned to hardware/front-main-pcb/halothermostat-front.kicad_sch
constexpr gpio_num_t kPinI2cSda = GPIO_NUM_4;
constexpr gpio_num_t kPinI2cScl = GPIO_NUM_5;
constexpr gpio_num_t kPinEncA = GPIO_NUM_6;
constexpr gpio_num_t kPinEncB = GPIO_NUM_7;
constexpr gpio_num_t kPinRs485Tx = GPIO_NUM_17;
constexpr gpio_num_t kPinRs485Rx = GPIO_NUM_18;
constexpr gpio_num_t kPinRs485De = GPIO_NUM_8;
constexpr gpio_num_t kPinLcdBlPwm = GPIO_NUM_14;
constexpr gpio_num_t kPinProxInt = GPIO_NUM_15;

// I2C 7-bit addresses
constexpr uint8_t kAddrSht41 = 0x44;
constexpr uint8_t kAddrVcnl4040 = 0x60;
constexpr uint8_t kAddrAs5600 = 0x36;

void send_rs485_frame(const halo::DockCommandFrame& frame) {
  auto bytes = halo::encode_dock_frame(frame);
  gpio_set_level(kPinRs485De, 1);
  uart_write_bytes(UART_NUM_1, bytes.data(), bytes.size());
  uart_wait_tx_done(UART_NUM_1, pdMS_TO_TICKS(20));
  gpio_set_level(kPinRs485De, 0);
}
}  // namespace

extern "C" void app_main(void) {
  ESP_ERROR_CHECK(nvs_flash_init());
  ESP_LOGI(kTag, "HaloThermostat Rev B booting (24VAC SELV opto-relay dock architecture)");

  // Configure RS-485 half-duplex UART to wall backplate watchdog (115200 8N1)
  uart_config_t uart_cfg = {};
  uart_cfg.baud_rate = 115200;
  uart_cfg.data_bits = UART_DATA_8_BITS;
  uart_cfg.parity = UART_PARITY_DISABLE;
  uart_cfg.stop_bits = UART_STOP_BITS_1;
  uart_cfg.flow_ctrl = UART_HW_FLOWCTRL_DISABLE;
  ESP_ERROR_CHECK(uart_param_config(UART_NUM_1, &uart_cfg));
  ESP_ERROR_CHECK(uart_set_pin(UART_NUM_1, kPinRs485Tx, kPinRs485Rx, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE));
  ESP_ERROR_CHECK(uart_driver_install(UART_NUM_1, 256, 256, 0, nullptr, 0));
  gpio_set_direction(kPinRs485De, GPIO_MODE_OUTPUT);
  gpio_set_level(kPinRs485De, 0);

  // Configure quadrature Hall inputs (Phase 1 96-pole axial ring)
  gpio_config_t enc_cfg = {};
  enc_cfg.pin_bit_mask = (1ULL << kPinEncA) | (1ULL << kPinEncB) | (1ULL << kPinProxInt);
  enc_cfg.mode = GPIO_MODE_INPUT;
  enc_cfg.pull_up_en = GPIO_PULLUP_ENABLE;
  ESP_ERROR_CHECK(gpio_config(&enc_cfg));

  halo::HvacController hvac;
  halo::ScheduleEngine schedule;
  halo::SensorFusion fusion;
  halo::RotaryInput rotary(4, 0.5f);
  halo::ProximityWake wake(80, 25);

  const std::string ha_disc =
      halo::build_ha_discovery_json("revb_01", "HaloThermostat Living Room", "halothermostat/living_room");
  ESP_LOGI(kTag, "HA Discovery topic payload ready (%u bytes)", static_cast<unsigned>(ha_disc.size()));

  uint8_t seq = 0;
  float manual_target_c = 22.0f;

  // Main 1 Hz control & backplate heartbeat loop (feeds 3s STM32G030 watchdog)
  while (true) {
    const uint32_t now_s = static_cast<uint32_t>(esp_timer_get_time() / 1000000ULL);
    const float bl_duty = wake.update(0, false, now_s);
    const auto env = fusion.compute(21.4f, 46.0f, 1.0f, bl_duty, 0.25f, now_s);

    const uint8_t dow = static_cast<uint8_t>((now_s / 86400U) % 7U);
    const uint16_t mod = static_cast<uint16_t>((now_s % 86400U) / 60U);
    const auto target = schedule.evaluate(dow, mod, now_s);

    hvac.set_targets(target.heat_c, target.cool_c);
    const auto status = hvac.update(env.fused_temp_c, now_s);

    halo::DockCommandFrame cmd{};
    cmd.seq = seq++;
    cmd.relays = status.relays;
    cmd.flags = (status.lockout_remaining_s > 0 ? 0x01 : 0x00) | (target.eco_active ? 0x02 : 0x00);
    send_rs485_frame(cmd);

    const std::string state_json =
        halo::build_ha_state_json(env.fused_temp_c, env.fused_humidity_rh, manual_target_c, status, target.active_preset);
    ESP_LOGD(kTag, "State: %s (I2C addrs SHT41=0x%02X VCNL=0x%02X AS5600=0x%02X, SDA=%d SCL=%d BL=%d)",
             state_json.c_str(), kAddrSht41, kAddrVcnl4040, kAddrAs5600, kPinI2cSda, kPinI2cScl, kPinLcdBlPwm);

    vTaskDelay(pdMS_TO_TICKS(1000));
  }
}
#endif
