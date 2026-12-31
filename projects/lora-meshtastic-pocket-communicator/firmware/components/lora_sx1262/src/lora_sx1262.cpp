#include "lora_sx1262.hpp"

#include <cmath>

namespace meshdeck::lora {

namespace {

constexpr RegionBand kRegions[] = {
    {"ISM433", 433920000U, 433050000U, 434790000U, 12, 0.10f},
    {"CN470",  470300000U, 470000000U, 510000000U, 19, 1.00f},
    {"EU868",  869525000U, 863000000U, 870000000U, 22, 0.10f},
    {"US915",  906875000U, 902000000U, 928000000U, 22, 1.00f},
    {"AS923",  923200000U, 920000000U, 925000000U, 16, 0.10f},
};

}  // namespace

const RegionBand* find_region_band(const std::string& name) {
  for (const auto& b : kRegions) {
    if (name == b.name) return &b;
  }
  return nullptr;
}

bool validate_radio_params(const RadioParams& p, const std::string& region_name) {
  const auto* band = find_region_band(region_name);
  if (!band) return false;
  if (p.freq_hz < band->min_freq_hz || p.freq_hz > band->max_freq_hz) return false;
  if (p.sf < 7 || p.sf > 12) return false;
  if (p.bw_khz != 125 && p.bw_khz != 250 && p.bw_khz != 500) return false;
  if (p.cr < 5 || p.cr > 8) return false;
  if (p.tx_power_dbm < 2 || p.tx_power_dbm > band->max_eirp_dbm) return false;
  return true;
}

uint32_t freq_hz_to_sx1262_reg(uint32_t freq_hz) {
  // SX1262 datasheet: rfFreq = freq_hz * 2^25 / 32e6
  return static_cast<uint32_t>(
      (static_cast<uint64_t>(freq_hz) << 25U) / 32000000ULL);
}

double compute_time_on_air_ms(const RadioParams& p, std::size_t payload_bytes) {
  double bw = static_cast<double>(p.bw_khz) * 1000.0;
  double t_sym = std::pow(2.0, static_cast<double>(p.sf)) / bw;  // seconds
  bool low_dr_opt = (t_sym >= 0.016);  // >= 16 ms symbol time
  double t_preamble = (static_cast<double>(p.preamble_len) + 4.25) * t_sym;
  double num = 8.0 * static_cast<double>(payload_bytes) - 4.0 * static_cast<double>(p.sf) +
               28.0 + (p.crc_on ? 16.0 : 0.0);
  double den = 4.0 * (static_cast<double>(p.sf) - (low_dr_opt ? 2.0 : 0.0));
  double payload_syms = 8.0 + std::fmax(std::ceil(num / den) * static_cast<double>(p.cr), 0.0);
  return (t_preamble + payload_syms * t_sym) * 1000.0;
}

double estimate_rx_sensitivity_dbm(uint8_t sf, uint16_t bw_khz) {
  // -174 dBm/Hz + 10*log10(BW_Hz) + NF(6 dB) + SNR_limit(SF)
  static constexpr double kSnrLimit[6] = {-7.5, -10.0, -12.5, -15.0, -17.5, -20.0};
  int idx = sf < 7 ? 0 : (sf > 12 ? 5 : sf - 7);
  double bw_hz = static_cast<double>(bw_khz) * 1000.0;
  return -174.0 + 10.0 * std::log10(bw_hz) + 6.0 + kSnrLimit[idx];
}

}  // namespace meshdeck::lora
