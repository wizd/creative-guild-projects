#pragma once

#include <cstdint>

namespace wattmeter::pins {

// 1:1 verified match with hardware/kicad/wattmeter-pd.kicad_sch & SPEC.md §2.2
static constexpr int kLcdDc = 0;
static constexpr int kLcdCs = 1;
static constexpr int kLcdSck = 2;
static constexpr int kLcdMosi = 3;
static constexpr int kInaAlertN = 4;
static constexpr int kPdIntN = 5;
static constexpr int kI2cSda = 6;
static constexpr int kI2cScl = 7;
static constexpr int kLcdRst = 8;
static constexpr int kJogPress = 9;
static constexpr int kLcdBl = 10;
static constexpr int kJogLeft = 20;
static constexpr int kJogRight = 21;

// I2C 7-bit addresses
static constexpr uint8_t kIna228Addr = 0x40;
static constexpr uint8_t kFusb302Addr = 0x22;
static constexpr uint8_t kQma7981Addr = 0x12;
static constexpr uint8_t kLis3dhAddr = 0x18;

// Electrical constants
static constexpr uint32_t kShuntMicroOhms = 10000;  // 10.0 mOhm 0.5% 2W 2512
static constexpr uint32_t kTelemetryHz = 100;       // 10ms cadence

}  // namespace wattmeter::pins
