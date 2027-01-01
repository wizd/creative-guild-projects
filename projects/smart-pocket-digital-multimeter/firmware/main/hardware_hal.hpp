#pragma once

#include "pocketmeter_core.hpp"
#include <cstdint>

namespace pocketmeter::hal {

// ESP32-C3-MINI-1 Pin Map (matches hardware/kicad/pocketmeter-dmm.kicad_sch 1:1)
constexpr int kPinPwmInDig = 0;
constexpr int kPinMuxVSel0 = 1;
constexpr int kPinMuxVSel1 = 2;
constexpr int kPinMuxRSel0 = 3;
constexpr int kPinMuxRSel1 = 4;
constexpr int kPinI2cSda   = 5;
constexpr int kPinI2cScl   = 6;
constexpr int kPinBtnHold  = 7;
constexpr int kPinBtnMode  = 8;
constexpr int kPinBtnRange = 9;
constexpr int kPinBuzzer   = 10;
constexpr int kPinLcdMosi  = 20;
constexpr int kPinLcdSclk  = 21;

constexpr uint8_t kAds1115Addr = 0x48;

// BLE Nordic UART-compatible Telemetry Service UUIDs
constexpr const char* kBleServiceUuid = "6e400001-b5a3-f393-e0a9-e50e24dcca9e";
constexpr const char* kBleRxCharUuid  = "6e400002-b5a3-f393-e0a9-e50e24dcca9e";
constexpr const char* kBleTxCharUuid  = "6e400003-b5a3-f393-e0a9-e50e24dcca9e";

void init_gpio_and_mux();
void select_voltage_mux(VoltageRange range, bool ohm_path);
void select_ohm_mux(ResistanceRange range);
void set_buzzer(bool on, uint32_t freq_hz = 4000);
bool read_ads1115_diff_volts(uint8_t mux_cfg, double& out_volts);
void read_freq_pwm(double& freq_hz, double& duty_pct);
void render_ips_frame(const TelemetryFrame& frame);
void emit_telemetry_usb_and_ble(const std::string& ndjson_line);

}  // namespace pocketmeter::hal
