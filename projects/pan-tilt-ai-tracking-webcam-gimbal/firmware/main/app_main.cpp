#include <cmath>
#include <cstdio>
#include <cstring>

#include "driver/gpio.h"
#include "driver/uart.h"
#include "driver/usb_serial_jtag.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs.h"
#include "nvs_flash.h"

#include "pinout.hpp"
#include "tmc2209_uart.hpp"
#include "trackcam/gimbal_controller.hpp"
#include "trackcam/protocol.hpp"

namespace {
constexpr const char* kTag = "trackcam";
trackcam::GimbalController g_ctrl;
float g_pan_step_accum = 0.0f;
float g_tilt_step_accum = 0.0f;

void emitStepPulses(int step_pin, int dir_pin, float delta_deg, float steps_per_deg, float& accum) {
    accum += delta_deg * steps_per_deg;
    const int steps = static_cast<int>(accum);
    if (steps == 0) return;
    accum -= static_cast<float>(steps);

    gpio_set_level(static_cast<gpio_num_t>(dir_pin), steps > 0 ? 1 : 0);
    const int count = steps > 0 ? steps : -steps;
    for (int i = 0; i < count; ++i) {
        gpio_set_level(static_cast<gpio_num_t>(step_pin), 1);
        esp_rom_delay_us(2);
        gpio_set_level(static_cast<gpio_num_t>(step_pin), 0);
        esp_rom_delay_us(2);
    }
}

void initTmc2209Bus() {
    uart_config_t cfg{};
    cfg.baud_rate = 115200;
    cfg.data_bits = UART_DATA_8_BITS;
    cfg.parity = UART_PARITY_DISABLE;
    cfg.stop_bits = UART_STOP_BITS_1;
    cfg.flow_ctrl = UART_HW_FLOWCTRL_DISABLE;
    uart_driver_install(UART_NUM_1, 256, 0, 0, nullptr, 0);
    uart_param_config(UART_NUM_1, &cfg);
    uart_set_pin(UART_NUM_1, trackcam::pins::kTmcUartTx, trackcam::pins::kTmcUartRx,
                 UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE);

    auto send = [](uint8_t addr, uint8_t reg, uint32_t val) {
        auto pkt = trackcam::Tmc2209Protocol::buildWriteDatagram(addr, reg, val);
        uart_write_bytes(UART_NUM_1, reinterpret_cast<const char*>(pkt.data()), pkt.size());
        vTaskDelay(pdMS_TO_TICKS(2));
    };

    // Enable PDN_DISABLE + UART control + StealthChop2 + 1/16 microstep with 256x interpolation
    send(0x00, trackcam::Tmc2209Protocol::kRegGconf, 0x000000C1);
    send(0x00, trackcam::Tmc2209Protocol::kRegIholdIrun,
         trackcam::Tmc2209Protocol::encodeIholdIrun(trackcam::MechanicalLimits::kPanCurrentMa, 140));
    send(0x00, trackcam::Tmc2209Protocol::kRegChopconf, 0x14000053);

    send(0x01, trackcam::Tmc2209Protocol::kRegGconf, 0x000000C1);
    send(0x01, trackcam::Tmc2209Protocol::kRegIholdIrun,
         trackcam::Tmc2209Protocol::encodeIholdIrun(trackcam::MechanicalLimits::kTiltCurrentMa, 90));
    send(0x01, trackcam::Tmc2209Protocol::kRegChopconf, 0x14000053);
}

void initGpios() {
    const uint64_t out_mask =
        (1ULL << trackcam::pins::kPanStep) | (1ULL << trackcam::pins::kPanDir) |
        (1ULL << trackcam::pins::kPanEn) | (1ULL << trackcam::pins::kTiltStep) |
        (1ULL << trackcam::pins::kTiltDir) | (1ULL << trackcam::pins::kTiltEn);
    gpio_config_t out_cfg{};
    out_cfg.pin_bit_mask = out_mask;
    out_cfg.mode = GPIO_MODE_OUTPUT;
    gpio_config(&out_cfg);

    const uint64_t in_mask =
        (1ULL << trackcam::pins::kHallPan) | (1ULL << trackcam::pins::kHallTilt) |
        (1ULL << trackcam::pins::kPrivacyButton);
    gpio_config_t in_cfg{};
    in_cfg.pin_bit_mask = in_mask;
    in_cfg.mode = GPIO_MODE_INPUT;
    in_cfg.pull_up_en = GPIO_PULLUP_ENABLE;
    gpio_config(&in_cfg);
}

void motionTask(void*) {
    TickType_t last_wake = xTaskGetTickCount();
    const TickType_t period = pdMS_TO_TICKS(5); // 200 Hz
    float prev_pan = 0.0f;
    float prev_tilt = 0.0f;
    uint32_t telemetry_div = 0;
    char tx_buf[256];

    while (true) {
        // Active-low Hall sensors and Privacy button
        const bool hall_pan = (gpio_get_level(static_cast<gpio_num_t>(trackcam::pins::kHallPan)) == 0);
        const bool hall_tilt = (gpio_get_level(static_cast<gpio_num_t>(trackcam::pins::kHallTilt)) == 0);
        const bool btn = (gpio_get_level(static_cast<gpio_num_t>(trackcam::pins::kPrivacyButton)) == 0);

        g_ctrl.updateHallSensors(hall_pan, hall_tilt);
        g_ctrl.updatePrivacyButton(btn);
        const auto t = g_ctrl.tick(trackcam::MechanicalLimits::kControlDt);

        // TMC2209 EN is active-low (0 = enabled, 1 = disabled/de-energized)
        gpio_set_level(static_cast<gpio_num_t>(trackcam::pins::kPanEn), t.pan_motor_enabled ? 0 : 1);
        gpio_set_level(static_cast<gpio_num_t>(trackcam::pins::kTiltEn), t.tilt_motor_enabled ? 0 : 1);

        if (t.pan_motor_enabled) {
            emitStepPulses(trackcam::pins::kPanStep, trackcam::pins::kPanDir,
                           t.pan_deg - prev_pan, trackcam::MechanicalLimits::kPanStepsPerDeg, g_pan_step_accum);
        }
        if (t.tilt_motor_enabled) {
            emitStepPulses(trackcam::pins::kTiltStep, trackcam::pins::kTiltDir,
                           t.tilt_deg - prev_tilt, trackcam::MechanicalLimits::kTiltStepsPerDeg, g_tilt_step_accum);
        }
        prev_pan = t.pan_deg;
        prev_tilt = t.tilt_deg;

        // Stream 20 Hz JSON telemetry over USB-CDC / WebSerial
        if (++telemetry_div >= 10) {
            telemetry_div = 0;
            const size_t n = trackcam::ProtocolHandler::formatTelemetryJson(t, tx_buf, sizeof(tx_buf) - 2);
            if (n > 0) {
                tx_buf[n] = '\n';
                usb_serial_jtag_write_bytes(tx_buf, n + 1, 0);
            }
        }
        vTaskDelayUntil(&last_wake, period);
    }
}

void serialTask(void*) {
    usb_serial_jtag_driver_config_t usb_cfg = USB_SERIAL_JTAG_DRIVER_CONFIG_DEFAULT();
    usb_serial_jtag_driver_install(&usb_cfg);

    char line[trackcam::ProtocolHandler::kMaxLineLen + 1];
    char resp[256];
    size_t pos = 0;
    uint8_t rx[64];

    while (true) {
        const int n = usb_serial_jtag_read_bytes(rx, sizeof(rx), pdMS_TO_TICKS(20));
        for (int i = 0; i < n; ++i) {
            const char c = static_cast<char>(rx[i]);
            if (c == '\r' || c == '\n') {
                if (pos > 0) {
                    line[pos] = '\0';
                    trackcam::ProtocolHandler::processLine(line, g_ctrl, resp, sizeof(resp) - 2);
                    const size_t rlen = std::strlen(resp);
                    resp[rlen] = '\n';
                    usb_serial_jtag_write_bytes(resp, rlen + 1, pdMS_TO_TICKS(20));
                    pos = 0;
                }
            } else if (pos < trackcam::ProtocolHandler::kMaxLineLen) {
                line[pos++] = c;
            }
        }
    }
}
} // namespace

extern "C" void app_main(void) {
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        nvs_flash_erase();
        nvs_flash_init();
    }
    initGpios();
    initTmc2209Bus();
    ESP_LOGI(kTag, "TrackCam AI ESP32-S3 Firmware v2.0 ready (200Hz S-Curve + Dual TMC2209)");

    xTaskCreatePinnedToCore(motionTask, "motion_200hz", 4096, nullptr, 10, nullptr, 1);
    xTaskCreatePinnedToCore(serialTask, "usb_cdc_proto", 4096, nullptr, 5, nullptr, 0);
}
