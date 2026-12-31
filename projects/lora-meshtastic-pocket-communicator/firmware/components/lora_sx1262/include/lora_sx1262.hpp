#pragma once

#include <cstddef>
#include <cstdint>
#include <string>

namespace meshdeck::lora {

struct RegionBand {
  const char* name;
  uint32_t default_freq_hz;
  uint32_t min_freq_hz;
  uint32_t max_freq_hz;
  int8_t max_eirp_dbm;
  float duty_cycle_limit;  // e.g. 0.10 for EU868 869.525MHz, 1.0 for US915
};

struct RadioParams {
  uint32_t freq_hz = 869525000U;
  uint8_t sf = 9;
  uint16_t bw_khz = 125;
  uint8_t cr = 5;  // 5..8 -> 4/5..4/8
  int8_t tx_power_dbm = 14;
  uint16_t preamble_len = 16;
  bool crc_on = true;
};

// Semtech SX1262 register/opcode subset
constexpr uint8_t kOpSetSleep = 0x84;
constexpr uint8_t kOpSetStandby = 0x80;
constexpr uint8_t kOpSetTx = 0x83;
constexpr uint8_t kOpSetRx = 0x82;
constexpr uint8_t kOpSetCad = 0xC5;
constexpr uint8_t kOpSetRfFrequency = 0x86;
constexpr uint8_t kOpSetPacketType = 0x8A;
constexpr uint8_t kOpSetModulationParams = 0x8B;
constexpr uint8_t kOpSetPacketParams = 0x8C;
constexpr uint8_t kOpSetDio3AsTcxoCtrl = 0x97;
constexpr uint8_t kOpSetDio2AsRfSwitchCtrl = 0x9D;

const RegionBand* find_region_band(const std::string& name);
bool validate_radio_params(const RadioParams& p, const std::string& region_name);
uint32_t freq_hz_to_sx1262_reg(uint32_t freq_hz);
double compute_time_on_air_ms(const RadioParams& p, std::size_t payload_bytes);
double estimate_rx_sensitivity_dbm(uint8_t sf, uint16_t bw_khz);

}  // namespace meshdeck::lora
