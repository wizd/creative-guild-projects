#pragma once

#include <cstdint>

namespace morsedot_hal {

// Pinout 1:1 aligned with hardware/kicad/morsedot.kicad_sch (Rev P2-A, ESP32-C3-MINI-1)
constexpr int kPinMuteBtn = 2;       // SW_MUTE (active-low, 10k pull-up + 100nF debounce)
constexpr int kPinTestBtn = 3;       // SW_TEST (active-low, 10k pull-up + 100nF debounce)
constexpr int kPinServoPwrEn = 4;    // High-side +5V_SERVO MOSFET gate driver (active-high -> Q3 -> Q1)
constexpr int kPinPcaOe = 5;         // PCA9685 OE# (active-low; 10k pull-up keeps outputs Hi-Z on reset)
constexpr int kPinI2cSda = 6;        // PCA9685 SDA (4.7k pull-up)
constexpr int kPinI2cScl = 7;        // PCA9685 SCL (4.7k pull-up)
constexpr int kPinBuzzer = 8;        // Piezo buzzer BZ1 low-side NMOS Q2 (LEDC PWM)
constexpr int kPinBoot = 9;          // ESP32-C3 strapping BOOT pin
constexpr int kPinStatusLed = 10;    // Internal amber diagnostic LED D_STAT

constexpr uint8_t kPca9685I2cAddr = 0x40;
constexpr uint32_t kI2cFreqHz = 400000;

}  // namespace morsedot_hal
