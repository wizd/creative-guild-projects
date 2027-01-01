#pragma once

#include <array>
#include <optional>
#include <string>
#include <vector>

#include "meter_core/types.hpp"

namespace smartplug {

struct MqttMessage {
  std::string topic;
  std::string payload;
  bool retain = false;
};

enum class ChannelCommandType : uint8_t {
  TurnOff = 0,
  TurnOn = 1,
  Toggle = 2,
  ClearFault = 3,
};

struct ParsedCommand {
  uint8_t channel_id = 0;  // 1..4
  ChannelCommandType command = ChannelCommandType::TurnOff;
};

class HaMqttProtocol {
 public:
  explicit HaMqttProtocol(std::string device_id, std::string base_topic = "smartplug",
                          std::string ha_prefix = "homeassistant");

  // Builds complete Home Assistant MQTT Auto-Discovery messages for all 4 channels
  // (switches + power/voltage/current/energy/fault sensors) and total strip power.
  std::vector<MqttMessage> build_discovery_messages(
      const std::array<ChannelConfig, kChannelCount>& channels) const;

  // Builds channel telemetry JSON payload + topic.
  MqttMessage build_channel_telemetry(const ChannelTelemetry& t) const;

  // Builds aggregated strip summary telemetry JSON.
  MqttMessage build_strip_summary(const std::array<ChannelTelemetry, kChannelCount>& channels,
                                  double board_temp_c) const;

  // Parses MQTT command topic + payload (e.g. "smartplug/<id>/ch1/set" -> "ON" / "OFF" / "CLEAR_FAULT").
  std::optional<ParsedCommand> parse_command(const std::string& topic,
                                             const std::string& payload) const;

 private:
  std::string device_id_;
  std::string base_topic_;
  std::string ha_prefix_;

  std::string device_block_json() const;
};

}  // namespace smartplug
