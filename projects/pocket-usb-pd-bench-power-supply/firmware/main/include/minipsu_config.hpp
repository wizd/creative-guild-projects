#pragma once

#include <cstdint>

namespace minipsu {

constexpr const char* kFirmwareVersion = "1.0.0";

// Electrical operating limits
constexpr uint16_t kMinVoltageMv = 1200;   // 1.20 V
constexpr uint16_t kMaxVoltageMv = 20000;  // 20.00 V
constexpr uint16_t kMinCurrentMa = 50;     // 0.05 A
constexpr uint16_t kMaxCurrentMa = 3000;   // 3.00 A
constexpr uint32_t kMaxPowerMw = 60000;    // 60.0 W

// Protection thresholds
constexpr uint16_t kHardOvpMv = 21500;          // 21.5 V absolute ceiling
constexpr uint16_t kTrackingOvpMarginMv = 1000; // Setpoint + 1.0 V tracking OVP
constexpr uint16_t kHardOcpMa = 3500;           // 3.50 A absolute ceiling
constexpr uint16_t kTrackingOcpMarginMa = 350;  // Limit + 0.35 A tracking OCP
constexpr int16_t  kReverseCurrentMa = -50;     // -50 mA anti-backfeed threshold
constexpr uint16_t kMinInputUvloMv = 4500;      // 4.50 V USB-PD undervoltage lockout
constexpr int16_t  kOtpTripDeciC = 800;         // 80.0 C power-stage over-temp trip
constexpr int16_t  kOtpResetDeciC = 650;        // 65.0 C safe hysteresis for fault clear

// Control loop & telemetry cadence
constexpr uint32_t kTelemetryPeriodMs = 20;  // 50 Hz USB-CDC / WebSerial telemetry
constexpr uint8_t  kFaultDebounceTicks = 2;  // 40 ms noise immunity on OVP/OCP/OTP

// I2C 7-bit addresses (matched to KiCad schematic)
constexpr uint8_t kAddrTps55288 = 0x74;
constexpr uint8_t kAddrIna226   = 0x40;
constexpr uint8_t kAddrFusb302  = 0x22;

// Shunt resistances in micro-ohms
constexpr uint32_t kInaShuntMicroOhms = 10000;  // 10 mOhm 2512 Kelvin shunt (R_SHUNT)
constexpr uint32_t kTpsShuntMicroOhms = 20000;  // 20 mOhm 1206 TPS55288 ISP/ISN shunt (R_ISP)

// ESP32-C3 GPIO Pinmap (1:1 match with hardware/kicad/minipsu.kicad_sch)
constexpr int kPinAdcNtc    = 0;
constexpr int kPinPdPg      = 1;
constexpr int kPinOutEn     = 2;
constexpr int kPinBtnOutput = 3;
constexpr int kPinSpiSck    = 4;
constexpr int kPinSpiMosi   = 5;
constexpr int kPinLcdCs     = 6;
constexpr int kPinLcdDc     = 7;
constexpr int kPinI2cSda    = 8;
constexpr int kPinI2cScl    = 9;
constexpr int kPinLcdBl     = 10;
constexpr int kPinEncSw     = 11;
constexpr int kPinTpsEn     = 12;
constexpr int kPinEncA      = 20;
constexpr int kPinEncB      = 21;

}  // namespace minipsu
