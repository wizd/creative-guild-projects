#pragma once

#include <cstdint>

// Exact GPIO mapping matching hardware/kicad/brewflow_main.kicad_sch (Rev 1.0)
namespace brewflow::pins {

constexpr int kVbatAdcGpio = 0;      // ADC1_CH0 (100k/100k 1% divider)
constexpr int kHx711DoutGpio = 1;    // HX711 DOUT (80Hz via JP1=HIGH)
constexpr int kHx711SckGpio = 3;     // HX711 PD_SCK (non-strapping)
constexpr int kTouchTimerGpio = 4;   // TTP223 #1 left TIMER electrode (active-HIGH)
constexpr int kTouchTareGpio = 5;    // TTP223 #2 right TARE electrode (active-HIGH)
constexpr int kOledSdaGpio = 6;      // I2C0 SDA (4.7k pull-up)
constexpr int kOledSclGpio = 7;      // I2C0 SCL (4.7k pull-up)
constexpr int kStatusLedGpio = 8;    // Active-LOW LED (10k pull-up for boot strap)
constexpr int kBootBtnGpio = 9;      // SW_BOOT tactile switch
constexpr int kOledResGpio = 10;     // SSD1306 hardware reset (active-LOW)
constexpr int kChgStatGpio = 20;     // TP4056 CHRG# open-drain (active-LOW)
constexpr int kVbusDetGpio = 21;     // USB 5V VBUS presence detect

constexpr uint8_t kOledI2cAddr = 0x3C;
constexpr uint32_t kOledI2cFreqHz = 400000;

}  // namespace brewflow::pins
