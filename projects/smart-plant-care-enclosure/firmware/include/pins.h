#pragma once

#include <cstdint>

namespace sprout::pins {

// Verified ESP32-C3-MINI-1 pinout (zero strapping/ADC2 conflicts, USB D-/D+ preserved)
static constexpr uint8_t kSoilAdc = 0;         // GPIO0  (ADC1_CH0, safe with WiFi active)
static constexpr uint8_t kDht22Data = 3;       // GPIO3  (DHT22 1-Wire + 10k pull-up)
static constexpr uint8_t kPumpCtrl = 4;        // GPIO4  (Low-side N-MOSFET gate + 10k pull-down)
static constexpr uint8_t kOledSda = 5;         // GPIO5  (I2C SDA, SSD1306 0x3C)
static constexpr uint8_t kOledScl = 6;         // GPIO6  (I2C SCL, SSD1306 0x3C)
static constexpr uint8_t kWaterLevelSw = 7;    // GPIO7  (Optional float switch, active-LOW)
static constexpr uint8_t kStatusLed = 8;       // GPIO8  (Active-LOW LED + 1k to 3.3V)
static constexpr uint8_t kUserBtn = 9;         // GPIO9  (BOOT/User button, active-LOW)

static constexpr uint8_t kOledI2cAddr = 0x3C;
static constexpr uint32_t kI2cClockHz = 400000;

}  // namespace sprout::pins
