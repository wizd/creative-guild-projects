#pragma once

#include <cstdint>

namespace smartplug::hal {

// Pinout aligned 1:1 with hardware/kicad/smartplug_meter.kicad_sch (ESP32-C3-MINI-1)
struct BoardPins {
  static constexpr int kI2cSda = 4;
  static constexpr int kI2cScl = 5;
  static constexpr int kInaAlert = 6;
  static constexpr int kBtnCh1 = 0;
  static constexpr int kBtnCh2 = 1;
  static constexpr int kBtnCh3 = 2;
  static constexpr int kBtnCh4 = 3;
  static constexpr int kEnCh1 = 7;
  static constexpr int kEnCh2 = 8;
  static constexpr int kEnCh3 = 9;
  static constexpr int kEnCh4 = 10;
  static constexpr int kSrData = 18;
  static constexpr int kSrClk = 19;
  static constexpr int kSrLatch = 20;
  static constexpr int kNtcAdc = 2;  // ADC1_CH2
};

// INA3221 I2C register map & shunt scaling (10 mOhm 1% 2512 Kelvin shunts)
struct Ina3221Spec {
  static constexpr uint8_t kAddrPrimary = 0x40;   // CH1=OUT1, CH2=OUT2, CH3=OUT3
  static constexpr uint8_t kAddrSecondary = 0x41; // CH1=OUT4, CH2=VBUS_IN, CH3=3V3
  static constexpr uint8_t kRegConfig = 0x00;
  static constexpr uint8_t kRegShunt1 = 0x01;
  static constexpr uint8_t kRegBus1 = 0x02;
  static constexpr double kShuntLsbUv = 40.0;     // 40 uV/LSB (bit 3)
  static constexpr double kBusLsbMv = 8.0;        // 8 mV/LSB (bit 3)
  static constexpr double kShuntOhm = 0.010;      // 10 mOhm
  static constexpr uint8_t kOledI2cAddr = 0x3C;   // 0.96" SSD1306 128x64
};

inline double decode_ina3221_bus_v(int16_t raw) {
  return static_cast<double>(raw >> 3) * (Ina3221Spec::kBusLsbMv / 1000.0);
}

inline double decode_ina3221_shunt_a(int16_t raw, double shunt_ohm = Ina3221Spec::kShuntOhm) {
  double shunt_v = static_cast<double>(raw >> 3) * (Ina3221Spec::kShuntLsbUv * 1e-6);
  return shunt_v / shunt_ohm;
}

}  // namespace smartplug::hal
