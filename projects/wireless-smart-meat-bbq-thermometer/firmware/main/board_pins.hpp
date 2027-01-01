#pragma once

#include <cstdint>

namespace roast::pins {

// Pinout strictly synced with hardware/roastprobe-pcb/roastprobe-ble.kicad_sch (Rev 2.0)
constexpr int kVbatSenseAdc = 0;   // GPIO0  (ADC1_CH0, optional Li-Ion / VSYS divider)
constexpr int kBuzzerPwm = 1;      // GPIO1  (LEDC 4 kHz -> Q1 MMBT3904 -> BZ1 90 dB)
constexpr int kBtnMinus = 2;       // GPIO2  (SW1 Target -, active low)
constexpr int kBtnPlus = 3;        // GPIO3  (SW2 Target +, active low)
constexpr int kSpiSck = 4;         // GPIO4  (SPI2 CLK: OLED + optional MAX31855K)
constexpr int kSpiMiso = 5;        // GPIO5  (SPI2 MISO: optional MAX31855K)
constexpr int kSpiMosi = 6;        // GPIO6  (SPI2 MOSI: 2.13" OLED/LCD)
constexpr int kOledCs = 7;         // GPIO7  (2.13" OLED/LCD Chip Select)
constexpr int kI2cSda = 8;         // GPIO8  (I2C0 SDA: ADS1115 @ 0x48)
constexpr int kBtnPreset = 9;      // GPIO9  (SW3 Meat Preset / Boot, active low)
constexpr int kI2cScl = 10;        // GPIO10 (I2C0 SCL: ADS1115 @ 0x48)
constexpr int kUsbDn = 18;         // GPIO18 (Native USB-C D-)
constexpr int kUsbDp = 19;         // GPIO19 (Native USB-C D+)
constexpr int kTcCsA = 20;         // GPIO20 (Optional MAX31855K Probe A CS / OLED DC)
constexpr int kTcCsB = 21;         // GPIO21 (Optional MAX31855K Probe B CS / OLED RST)

constexpr uint8_t kAds1115I2cAddr = 0x48;
constexpr uint32_t kBuzzerFreqHz = 4000;

// BLE GATT UUIDs matching software/roastprobe-app/src/core/bleClient.ts
constexpr const char* kBleServiceUuid = "85000001-526f-6173-7450-726f-6265-424c4530";
constexpr const char* kBleTelemetryCharUuid = "85000002-526f-6173-7450-726f-6265-424c4530";
constexpr const char* kBleControlCharUuid = "85000003-526f-6173-7450-726f-6265-424c4530";

}  // namespace roast::pins
