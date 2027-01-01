#pragma once

namespace dockpower::pins {

// I2C0 shared bus: 2x INA3221 (0x40, 0x41) + 4x SW3518S PD controllers (via TCA9548A or CS mux)
constexpr int kI2cSda = 8;
constexpr int kI2cScl = 9;
constexpr uint8_t kIna3221AddrAB = 0x40; // C1, C2, Input Bus
constexpr uint8_t kIna3221AddrCD = 0x41; // C3, C4, Fan/Aux
constexpr uint8_t kSw3518sAddr = 0x3C;

// SPI2 -> 2.0" 320x240 ST7789V Landscape IPS
constexpr int kLcdSclk = 12;
constexpr int kLcdMosi = 11;
constexpr int kLcdCs = 10;
constexpr int kLcdDc = 13;
constexpr int kLcdRst = 14;
constexpr int kLcdBl = 21;

// Side EC11 Knurled Rotary Encoder (+X wall)
constexpr int kEncA = 4;
constexpr int kEncB = 5;
constexpr int kEncSw = 6;

// 4010 24V PWM Exhaust Fan + Dual NTC 10k B3950 ADC channels
constexpr int kFanPwm = 15;
constexpr int kFanTach = 16;
constexpr int kAdcNtcAB = 1; // GPIO1 / ADC1_CH0
constexpr int kAdcNtcCD = 2; // GPIO2 / ADC1_CH1

// Front Light-Pipe Status LEDs (aligned to C1-C4 on I/O sub-board)
constexpr int kLedPorts[4] = {38, 39, 40, 41};

} // namespace dockpower::pins
