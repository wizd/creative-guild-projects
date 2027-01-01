#pragma once

// Exact GPIO mapping matching hardware/kicad/pinout.json & streamkey_lcd.kicad_sch (Rev 2.0)
namespace streamkey::pins {

// Native USB-OTG FS (ESP32-S3 dedicated pins)
constexpr int kUsbDm = 19;
constexpr int kUsbDp = 20;

// High-speed SPI display bus (Option A: 3.5" 480x320 ST7796S/ILI9488; Option B: 6x 0.85" GC9107)
constexpr int kSpiMosi = 11;
constexpr int kSpiSclk = 12;
constexpr int kSpiMiso = 13;
constexpr int kDispCs0 = 10; // Primary 3.5" IPS CS (also Key 1 CS in 6-screen mode)
constexpr int kDispDc  = 14;
constexpr int kDispRst = 21;
constexpr int kBlPwm   = 47; // Drives AO3400A N-MOSFET (Q1) for 20 kHz PWM dimming

// Option B: 6-screen individual chip-select lines on J3
constexpr int kSixScreenCs[6] = {10, 9, 8, 18, 17, 16};

// 2x3 Anti-Ghosting Key Matrix on J4 (with 6x 1N4148W diodes D2..D7)
constexpr int kMatrixRows[2] = {4, 5};
constexpr int kMatrixCols[3] = {6, 7, 15};

// Phase 1 Capacitive Touch Overlay (I2C on J5)
constexpr int kI2cSda = 41;
constexpr int kI2cScl = 42;
constexpr int kTpInt  = 40;
constexpr int kTpRst  = 39;

// 2x Bottom Page Controls on J6 (ESP32-S3 TOUCH1 / TOUCH2 or tactile switch)
constexpr int kPageLeft  = 1;
constexpr int kPageRight = 2;

// Service & Status
constexpr int kBootBtn   = 0;
constexpr int kStatusLed = 48;
constexpr int kUartTx    = 43;
constexpr int kUartRx    = 44;

} // namespace streamkey::pins
