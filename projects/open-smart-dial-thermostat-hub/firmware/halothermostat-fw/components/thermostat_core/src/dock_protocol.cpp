#include "dock_protocol.hpp"

#include <cstdio>
#include <sstream>

namespace halo {

uint16_t crc16_ccitt(const uint8_t* data, size_t len) {
  uint16_t crc = 0xFFFFu;
  for (size_t i = 0; i < len; ++i) {
    crc ^= static_cast<uint16_t>(data[i]) << 8;
    for (int bit = 0; bit < 8; ++bit) {
      if ((crc & 0x8000u) != 0) {
        crc = static_cast<uint16_t>((crc << 1) ^ 0x1021u);
      } else {
        crc = static_cast<uint16_t>(crc << 1);
      }
    }
  }
  return crc;
}

std::array<uint8_t, 7> encode_dock_frame(const DockCommandFrame& cmd) {
  std::array<uint8_t, 7> buf{};
  buf[0] = 0xAA;
  buf[1] = 0x55;
  buf[2] = cmd.seq;
  uint8_t safe_mask = cmd.relays.to_bitmask();
  // Wire-level safety guard: never encode both W (0x01) and Y (0x02) simultaneously
  if ((safe_mask & 0x03u) == 0x03u) {
    safe_mask &= static_cast<uint8_t>(~0x03u);
  }
  buf[3] = safe_mask;
  buf[4] = cmd.flags;
  const uint16_t crc = crc16_ccitt(buf.data(), 5);
  buf[5] = static_cast<uint8_t>((crc >> 8) & 0xFFu);
  buf[6] = static_cast<uint8_t>(crc & 0xFFu);
  return buf;
}

bool decode_dock_frame(const uint8_t* buf, size_t len, DockCommandFrame& out) {
  if (buf == nullptr || len < 7) return false;
  if (buf[0] != 0xAA || buf[1] != 0x55) return false;
  const uint16_t expected = crc16_ccitt(buf, 5);
  const uint16_t got = static_cast<uint16_t>((static_cast<uint16_t>(buf[5]) << 8) | buf[6]);
  if (expected != got) return false;
  // Reject illegal W+Y simultaneous bitmask even if CRC matched
  if ((buf[3] & 0x03u) == 0x03u) return false;
  out.seq = buf[2];
  out.relays = RelayState::from_bitmask(buf[3]);
  out.flags = buf[4];
  return true;
}

const char* hvac_mode_str(HvacMode mode) {
  switch (mode) {
    case HvacMode::OFF: return "off";
    case HvacMode::HEAT: return "heat";
    case HvacMode::COOL: return "cool";
    case HvacMode::AUTO: return "auto";
    case HvacMode::FAN_ONLY: return "fan_only";
  }
  return "off";
}

const char* hvac_action_str(HvacAction action) {
  switch (action) {
    case HvacAction::IDLE: return "idle";
    case HvacAction::HEATING: return "heating";
    case HvacAction::COOLING: return "cooling";
    case HvacAction::FAN: return "fan";
    case HvacAction::LOCKED_OUT: return "idle";
  }
  return "idle";
}

const char* preset_mode_str(PresetMode preset) {
  switch (preset) {
    case PresetMode::SCHEDULE: return "none";
    case PresetMode::HOLD: return "home";
    case PresetMode::ECO_AWAY: return "eco";
  }
  return "none";
}

std::string build_ha_discovery_json(const std::string& device_id,
                                    const std::string& device_name,
                                    const std::string& topic_prefix) {
  std::ostringstream os;
  os << "{"
     << "\"name\":\"" << device_name << "\","
     << "\"unique_id\":\"halothermostat_" << device_id << "\","
     << "\"availability_topic\":\"" << topic_prefix << "/availability\","
     << "\"mode_command_topic\":\"" << topic_prefix << "/cmd/mode\","
     << "\"mode_state_topic\":\"" << topic_prefix << "/state\","
     << "\"mode_state_template\":\"{{ value_json.mode }}\","
     << "\"action_topic\":\"" << topic_prefix << "/state\","
     << "\"action_template\":\"{{ value_json.action }}\","
     << "\"temperature_command_topic\":\"" << topic_prefix << "/cmd/target_temp\","
     << "\"temperature_state_topic\":\"" << topic_prefix << "/state\","
     << "\"temperature_state_template\":\"{{ value_json.target_temp }}\","
     << "\"current_temperature_topic\":\"" << topic_prefix << "/state\","
     << "\"current_temperature_template\":\"{{ value_json.current_temp }}\","
     << "\"current_humidity_topic\":\"" << topic_prefix << "/state\","
     << "\"current_humidity_template\":\"{{ value_json.humidity }}\","
     << "\"preset_mode_command_topic\":\"" << topic_prefix << "/cmd/preset\","
     << "\"preset_mode_state_topic\":\"" << topic_prefix << "/state\","
     << "\"preset_mode_value_template\":\"{{ value_json.preset }}\","
     << "\"modes\":[\"off\",\"heat\",\"cool\",\"auto\",\"fan_only\"],"
     << "\"preset_modes\":[\"none\",\"home\",\"eco\"],"
     << "\"min_temp\":10,\"max_temp\":32,\"temp_step\":0.5,"
     << "\"device\":{\"identifiers\":[\"halothermostat_" << device_id << "\"],"
     << "\"name\":\"" << device_name << "\",\"model\":\"HaloThermostat Rev B\",\"manufacturer\":\"Creative Guild MIT\"}"
     << "}";
  return os.str();
}

std::string build_ha_state_json(float current_temp_c,
                                float humidity_rh,
                                float target_temp_c,
                                const HvacStatus& status,
                                PresetMode preset) {
  char buf[384];
  std::snprintf(
      buf, sizeof(buf),
      "{\"current_temp\":%.2f,\"humidity\":%.1f,\"target_temp\":%.1f,"
      "\"mode\":\"%s\",\"action\":\"%s\",\"preset\":\"%s\","
      "\"lockout_s\":%u,\"relays\":{\"w\":%s,\"y\":%s,\"g\":%s,\"ob\":%s}}",
      current_temp_c, humidity_rh, target_temp_c,
      hvac_mode_str(status.mode), hvac_action_str(status.action), preset_mode_str(preset),
      static_cast<unsigned>(status.lockout_remaining_s),
      status.relays.w_heat ? "true" : "false",
      status.relays.y_cool ? "true" : "false",
      status.relays.g_fan ? "true" : "false",
      status.relays.ob_reversing ? "true" : "false");
  return std::string(buf);
}

}  // namespace halo
