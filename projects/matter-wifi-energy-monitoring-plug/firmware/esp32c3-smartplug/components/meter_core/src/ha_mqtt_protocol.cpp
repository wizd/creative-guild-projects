#include "meter_core/ha_mqtt_protocol.hpp"

#include <algorithm>
#include <cctype>
#include <iomanip>
#include <sstream>

namespace smartplug {

namespace {
std::string fmt_fixed(double v, int prec) {
  std::ostringstream oss;
  oss << std::fixed << std::setprecision(prec) << v;
  return oss.str();
}

std::string json_escape(const std::string& s) {
  std::string out;
  out.reserve(s.size() + 4);
  for (char c : s) {
    if (c == '"' || c == '\\') out.push_back('\\');
    out.push_back(c);
  }
  return out;
}
}  // namespace

HaMqttProtocol::HaMqttProtocol(std::string device_id, std::string base_topic,
                               std::string ha_prefix)
    : device_id_(std::move(device_id)),
      base_topic_(std::move(base_topic)),
      ha_prefix_(std::move(ha_prefix)) {}

std::string HaMqttProtocol::device_block_json() const {
  std::ostringstream oss;
  oss << R"({"identifiers":[")" << json_escape(device_id_)
      << R"("],"name":"SmartPlug Meter 04","manufacturer":"Creative Guild","model":"ESP32C3-INA3221-4CH","sw_version":"2.0.0"})";
  return oss.str();
}

std::vector<MqttMessage> HaMqttProtocol::build_discovery_messages(
    const std::array<ChannelConfig, kChannelCount>& channels) const {
  std::vector<MqttMessage> msgs;
  const std::string dev = device_block_json();
  const std::string avail = base_topic_ + "/" + device_id_ + "/status";

  for (const auto& ch : channels) {
    std::string cid = "ch" + std::to_string(ch.id);
    std::string state_topic = base_topic_ + "/" + device_id_ + "/" + cid + "/telemetry";
    std::string cmd_topic = base_topic_ + "/" + device_id_ + "/" + cid + "/set";

    // Switch entity
    {
      std::ostringstream p;
      p << R"({"name":")" << json_escape(ch.name) << R"( Switch","unique_id":")"
        << json_escape(device_id_) << "_" << cid << R"(_switch","command_topic":")" << cmd_topic
        << R"(","state_topic":")" << state_topic
        << R"(","value_template":"{{ 'ON' if value_json.state in ['ON','SOFT_START'] else 'OFF' }}")"
        << R"(,"payload_on":"ON","payload_off":"OFF","availability_topic":")" << avail
        << R"(","device":)" << dev << "}";
      msgs.push_back({ha_prefix_ + "/switch/" + device_id_ + "_" + cid + "/config", p.str(), true});
    }

    // Power, Voltage, Current, Energy sensors
    struct SensorDef {
      const char* key;
      const char* label;
      const char* dev_class;
      const char* state_class;
      const char* unit;
      const char* tpl;
    };
    const SensorDef defs[] = {
        {"power", "Power", "power", "measurement", "W", "{{ value_json.power_w }}"},
        {"voltage", "Voltage", "voltage", "measurement", "V", "{{ value_json.voltage_v }}"},
        {"current", "Current", "current", "measurement", "A", "{{ value_json.current_a }}"},
        {"energy", "Energy", "energy", "total_increasing", "kWh",
         "{{ (value_json.total_energy_wh / 1000) | round(4) }}"},
    };
    for (const auto& d : defs) {
      std::ostringstream p;
      p << R"({"name":")" << json_escape(ch.name) << " " << d.label << R"(","unique_id":")"
        << json_escape(device_id_) << "_" << cid << "_" << d.key << R"(","state_topic":")"
        << state_topic << R"(","device_class":")" << d.dev_class << R"(","state_class":")"
        << d.state_class << R"(","unit_of_measurement":")" << d.unit << R"(","value_template":")"
        << d.tpl << R"(","availability_topic":")" << avail << R"(","device":)" << dev << "}";
      msgs.push_back({ha_prefix_ + "/sensor/" + device_id_ + "_" + cid + "_" + d.key + "/config",
                      p.str(), true});
    }
  }

  // Strip-level total power sensor
  {
    std::string sum_topic = base_topic_ + "/" + device_id_ + "/summary";
    std::ostringstream p;
    p << R"({"name":"Total Power","unique_id":")" << json_escape(device_id_)
      << R"(_total_power","state_topic":")" << sum_topic
      << R"(","device_class":"power","state_class":"measurement","unit_of_measurement":"W")"
      << R"(,"value_template":"{{ value_json.total_power_w }}","availability_topic":")" << avail
      << R"(","device":)" << dev << "}";
    msgs.push_back({ha_prefix_ + "/sensor/" + device_id_ + "_total_power/config", p.str(), true});
  }

  return msgs;
}

MqttMessage HaMqttProtocol::build_channel_telemetry(const ChannelTelemetry& t) const {
  std::ostringstream p;
  p << R"({"channel":)" << static_cast<int>(t.id) << R"(,"state":")"
    << switch_state_to_string(t.state) << R"(","last_event":")"
    << fault_reason_to_string(t.last_event) << R"(","voltage_v":)" << fmt_fixed(t.voltage_v, 3)
    << R"(,"current_a":)" << fmt_fixed(t.current_a, 3) << R"(,"power_w":)"
    << fmt_fixed(t.power_w, 2) << R"(,"peak_power_w":)" << fmt_fixed(t.peak_power_w, 2)
    << R"(,"total_energy_wh":)" << fmt_fixed(t.total_energy_wh, 4) << R"(,"daily_energy_wh":)"
    << fmt_fixed(t.daily_energy_wh, 4) << R"(,"standby_elapsed_s":)" << t.standby_elapsed_s << "}";
  return {base_topic_ + "/" + device_id_ + "/ch" + std::to_string(t.id) + "/telemetry", p.str(),
          false};
}

MqttMessage HaMqttProtocol::build_strip_summary(
    const std::array<ChannelTelemetry, kChannelCount>& channels, double board_temp_c) const {
  double total_w = 0.0;
  double total_wh = 0.0;
  for (const auto& c : channels) {
    total_w += c.power_w;
    total_wh += c.total_energy_wh;
  }
  std::ostringstream p;
  p << R"({"total_power_w":)" << fmt_fixed(total_w, 2) << R"(,"total_energy_wh":)"
    << fmt_fixed(total_wh, 4) << R"(,"board_temp_c":)" << fmt_fixed(board_temp_c, 1) << "}";
  return {base_topic_ + "/" + device_id_ + "/summary", p.str(), false};
}

std::optional<ParsedCommand> HaMqttProtocol::parse_command(const std::string& topic,
                                                           const std::string& payload) const {
  std::string prefix = base_topic_ + "/" + device_id_ + "/ch";
  if (topic.rfind(prefix, 0) != 0) return std::nullopt;
  std::string rest = topic.substr(prefix.size());
  if (rest.size() != 5 || rest.substr(1) != "/set") return std::nullopt;
  if (rest[0] < '1' || rest[0] > '4') return std::nullopt;

  uint8_t ch_id = static_cast<uint8_t>(rest[0] - '0');
  std::string up;
  for (char c : payload) {
    if (!std::isspace(static_cast<unsigned char>(c))) {
      up.push_back(static_cast<char>(std::toupper(static_cast<unsigned char>(c))));
    }
  }

  if (up == "ON" || up == "1" || up == "TRUE") {
    return ParsedCommand{ch_id, ChannelCommandType::TurnOn};
  }
  if (up == "OFF" || up == "0" || up == "FALSE") {
    return ParsedCommand{ch_id, ChannelCommandType::TurnOff};
  }
  if (up == "TOGGLE") {
    return ParsedCommand{ch_id, ChannelCommandType::Toggle};
  }
  if (up == "CLEAR_FAULT" || up == "RESET") {
    return ParsedCommand{ch_id, ChannelCommandType::ClearFault};
  }
  return std::nullopt;
}

}  // namespace smartplug
