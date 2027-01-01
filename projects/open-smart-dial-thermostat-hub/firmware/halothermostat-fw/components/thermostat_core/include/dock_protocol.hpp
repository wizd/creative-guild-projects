#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <string>

#include "thermostat_types.hpp"

namespace halo {

struct DockCommandFrame {
  uint8_t seq = 0;
  RelayState relays{};
  uint8_t flags = 0;  // bit 0: compressor_guard_active, bit 1: eco_mode
};

uint16_t crc16_ccitt(const uint8_t* data, size_t len);
std::array<uint8_t, 7> encode_dock_frame(const DockCommandFrame& cmd);
bool decode_dock_frame(const uint8_t* buf, size_t len, DockCommandFrame& out);

// Home Assistant MQTT Climate Auto-Discovery & state serialization
std::string build_ha_discovery_json(const std::string& device_id,
                                    const std::string& device_name,
                                    const std::string& topic_prefix);

std::string build_ha_state_json(float current_temp_c,
                                float humidity_rh,
                                float target_temp_c,
                                const HvacStatus& status,
                                PresetMode preset);

const char* hvac_mode_str(HvacMode mode);
const char* hvac_action_str(HvacAction action);
const char* preset_mode_str(PresetMode preset);

}  // namespace halo
