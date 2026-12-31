#pragma once

#include <cstdint>

namespace minipsu {

namespace ina226 {
constexpr uint8_t kRegConfig  = 0x00;
constexpr uint8_t kRegShuntV  = 0x01;
constexpr uint8_t kRegBusV    = 0x02;
constexpr uint8_t kRegPower   = 0x03;
constexpr uint8_t kRegCurrent = 0x04;
constexpr uint8_t kRegCalib   = 0x05;

// INA226 constants: Bus LSB = 1.25 mV, Shunt LSB = 2.5 uV
// With 10 mOhm shunt and Current_LSB = 0.25 mA/bit (250 uA):
// CAL = trunc(0.00512 / (0.00025 * 0.010)) = 2048 (0x0800)
uint16_t compute_calibration(uint32_t shunt_uohm, uint32_t current_lsb_ua);

// Convert raw big-endian 16-bit bus register to mV
uint16_t raw_bus_to_mv(uint16_t raw_bus);

// Convert signed 16-bit shunt voltage register (2.5 uV/LSB) directly to signed mA
int16_t raw_shunt_to_ma(int16_t raw_shunt, uint32_t shunt_uohm);

// Convert signed 16-bit current register to signed mA
int16_t raw_current_to_ma(int16_t raw_current, uint32_t current_lsb_ua);

// Compute power in mW safely without 32-bit overflow
uint32_t compute_power_mw(uint16_t v_mv, int16_t i_ma);

}  // namespace ina226
}  // namespace minipsu
