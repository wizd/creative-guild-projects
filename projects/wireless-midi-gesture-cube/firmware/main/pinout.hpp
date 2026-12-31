#pragma once

// Exact GPIO assignments matching hardware/kicad/pipocube.kicad_sch (Rev 2.0)
namespace pipo::pins {

// ICM-42688-P 6-axis IMU (SPI2 host, up to 24 MHz)
constexpr int kImuCs   = 10;
constexpr int kImuMosi = 11;
constexpr int kImuSck  = 12;
constexpr int kImuMiso = 13;
constexpr int kImuInt1 = 14;

// Analog sensors (ADC1)
constexpr int kFsrAdc  = 4;  // ADC1_CH3: Ø18mm FSR divider (10k 1% + 100nF)
constexpr int kVbatAdc = 5;  // ADC1_CH4: 100k/100k LiPo voltage divider

// 4x Side-emitting SK6812-SIDE-A RGB LED ring via 74AHCT1G125 level shifter
constexpr int kLedDin  = 6;
constexpr int kLedCount = 4; // D1(Left), D2(Front), D3(Right), D4(Rear)

// Power / Mode side tactile switch (SW1) & charger status
constexpr int kBtnMode = 7;  // Active-low, 10k pull-up + 100nF debounce, RTC wake
constexpr int kChgStat = 8;  // Active-low open-drain from MCP73831 STAT

// Native USB-OTG (TinyUSB MIDI + Serial)
constexpr int kUsbDn   = 19;
constexpr int kUsbDp   = 20;

}  // namespace pipo::pins
