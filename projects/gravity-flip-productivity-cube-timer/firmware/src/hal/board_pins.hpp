#pragma once

#include <cstdint>

namespace studyfocus::pins {

// Exact GPIO mapping for StudyFocus Flip v1.0 44x44mm RP2040 Mainboard
constexpr uint8_t kI2c0Sda       = 0;   // LIS3DH (0x18) + DRV2605L (0x5A)
constexpr uint8_t kI2c0Scl       = 1;
constexpr uint8_t kLis3dhInt1    = 2;   // Hardware interrupt wake on flip
constexpr uint8_t kOledCs        = 3;   // SPI0 CS
constexpr uint8_t kOledDc        = 4;   // SPI0 Data/Command
constexpr uint8_t kOledRst       = 5;   // Display Reset
constexpr uint8_t kDrv2605En     = 6;   // LRA Haptic Driver Enable
constexpr uint8_t kBuzzerPwm     = 7;   // 2N7002 MOSFET gate -> MLT-5020
constexpr uint8_t kMuteSwitch    = 8;   // MSK12C02 SPDT hardware mute input
constexpr uint8_t kStatusLedDin  = 9;   // WS2812B-2020 data
constexpr uint8_t kUserButton    = 10;  // TS-1187A tactile switch (active low)
constexpr uint8_t kOledBacklight = 11;  // Display backlight PWM
constexpr uint8_t kSpi0Sck       = 18;
constexpr uint8_t kSpi0Mosi      = 19;
constexpr uint8_t kAdcVbat       = 26;  // ADC0: 100k/100k LiPo voltage divider

// I2C 7-bit addresses
constexpr uint8_t kLis3dhAddr    = 0x18;
constexpr uint8_t kDrv2605Addr   = 0x5A;

// W25Q16 Flash offset for 200-session ring buffer (last 4KB sector of 2MB Flash)
constexpr uint32_t kFlashSessionOffset = (2u * 1024u * 1024u) - 4096u;

}  // namespace studyfocus::pins
