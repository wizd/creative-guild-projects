#include "ir_hub_core.hpp"

#include <algorithm>
#include <sstream>

namespace irhub {

void MacroScheduler::register_macro(SceneMacro macro) {
    auto it = std::find_if(macros_.begin(), macros_.end(), [&](const SceneMacro& m) { return m.id == macro.id; });
    if (it != macros_.end()) {
        *it = std::move(macro);
    } else {
        macros_.push_back(std::move(macro));
    }
}

bool MacroScheduler::trigger_macro(const std::string& macro_id, uint64_t now_ms) {
    auto it = std::find_if(macros_.begin(), macros_.end(), [&](const SceneMacro& m) { return m.id == macro_id; });
    if (it == macros_.end() || it->steps.empty()) return false;

    uint64_t t = now_ms;
    for (const auto& step : it->steps) {
        queue_.push_back({t, it->id, step.label, step.frame});
        t += step.delay_after_ms;
    }
    return true;
}

size_t MacroScheduler::tick(uint64_t now_ms, const TxCallback& on_tx) {
    size_t executed = 0;
    std::vector<PendingTx> remaining;
    remaining.reserve(queue_.size());
    for (auto& item : queue_) {
        if (item.execute_at_ms <= now_ms) {
            if (on_tx) on_tx(item.frame, item.step_label);
            ++executed;
        } else {
            remaining.push_back(std::move(item));
        }
    }
    queue_ = std::move(remaining);
    return executed;
}

size_t MacroScheduler::check_daily_schedule(uint8_t hour, uint8_t minute, uint64_t now_ms) {
    int key = static_cast<int>(hour) * 60 + static_cast<int>(minute);
    if (key == last_schedule_minute_key_) return 0;

    size_t triggered = 0;
    for (const auto& m : macros_) {
        if (m.schedule_enabled && m.schedule_hour == hour && m.schedule_minute == minute) {
            if (trigger_macro(m.id, now_ms)) {
                ++triggered;
            }
        }
    }
    if (triggered > 0) {
        last_schedule_minute_key_ = key;
    }
    return triggered;
}

ClimateAutomationEngine::ClimateAutomationEngine(ClimateRule rule) : rule_(std::move(rule)) {}

void ClimateAutomationEngine::update_rule(const ClimateRule& rule) {
    rule_ = rule;
}

ClimateAction ClimateAutomationEngine::evaluate(float temp_c, uint64_t now_ms, IrFrame* out_frame) {
    if (!rule_.enabled) return ClimateAction::NONE;
    if (has_triggered_ && (now_ms - last_action_ms_) < rule_.cooldown_ms) {
        return ClimateAction::NONE;
    }

    if (!ac_cooling_ && temp_c >= rule_.cool_on_temp_c) {
        ac_cooling_ = true;
        has_triggered_ = true;
        last_action_ms_ = now_ms;
        if (out_frame) *out_frame = rule_.cool_on_frame;
        return ClimateAction::COOL_ON;
    }

    if (ac_cooling_ && temp_c <= rule_.cool_off_temp_c) {
        ac_cooling_ = false;
        has_triggered_ = true;
        last_action_ms_ = now_ms;
        if (out_frame) *out_frame = rule_.ac_off_frame;
        return ClimateAction::AC_OFF;
    }

    return ClimateAction::NONE;
}

std::string HaDiscoveryBuilder::escape_json(const std::string& s) {
    std::string out;
    out.reserve(s.size() + 8);
    for (char c : s) {
        switch (c) {
            case '"': out += "\\\""; break;
            case '\\': out += "\\\\"; break;
            case '\n': out += "\\n"; break;
            case '\r': out += "\\r"; break;
            case '\t': out += "\\t"; break;
            default: out.push_back(c); break;
        }
    }
    return out;
}

std::string HaDiscoveryBuilder::device_block(
    const std::string& device_id,
    const std::string& device_name,
    const std::string& sw_version) {
    std::ostringstream oss;
    oss << "{\"identifiers\":[\"irhub_" << escape_json(device_id) << "\"],"
        << "\"name\":\"" << escape_json(device_name) << "\","
        << "\"manufacturer\":\"Creative Guild Open Hardware\","
        << "\"model\":\"IR-Blaster Hub 360 (ESP32-C3)\","
        << "\"sw_version\":\"" << escape_json(sw_version) << "\"}";
    return oss.str();
}

std::vector<HaDiscoveryMessage> HaDiscoveryBuilder::build_all(
    const std::string& device_id,
    const std::string& device_name,
    const std::string& sw_version,
    const std::vector<std::string>& button_ids,
    const std::vector<SceneMacro>& macros) {
    std::vector<HaDiscoveryMessage> msgs;
    const std::string dev = device_block(device_id, device_name, sw_version);
    const std::string base = "irhub/" + device_id;

    // 1. SHT40 Temperature Sensor
    {
        std::ostringstream p;
        p << "{\"name\":\"Room Temperature\",\"unique_id\":\"irhub_" << escape_json(device_id) << "_temp\","
          << "\"state_topic\":\"" << escape_json(base) << "/sensors\","
          << "\"value_template\":\"{{ value_json.temperature_c }}\","
          << "\"device_class\":\"temperature\",\"unit_of_measurement\":\"°C\","
          << "\"availability_topic\":\"" << escape_json(base) << "/status\","
          << "\"device\":" << dev << "}";
        msgs.push_back({"homeassistant/sensor/irhub_" + device_id + "_temp/config", p.str()});
    }

    // 2. SHT40 Humidity Sensor
    {
        std::ostringstream p;
        p << "{\"name\":\"Room Humidity\",\"unique_id\":\"irhub_" << escape_json(device_id) << "_hum\","
          << "\"state_topic\":\"" << escape_json(base) << "/sensors\","
          << "\"value_template\":\"{{ value_json.humidity_rh }}\","
          << "\"device_class\":\"humidity\",\"unit_of_measurement\":\"%\","
          << "\"availability_topic\":\"" << escape_json(base) << "/status\","
          << "\"device\":" << dev << "}";
        msgs.push_back({"homeassistant/sensor/irhub_" + device_id + "_hum/config", p.str()});
    }

    // 3. Climate Auto-Link Switch
    {
        std::ostringstream p;
        p << "{\"name\":\"Auto AC Climate Link\",\"unique_id\":\"irhub_" << escape_json(device_id) << "_autoclimate\","
          << "\"command_topic\":\"" << escape_json(base) << "/climate/auto/set\","
          << "\"state_topic\":\"" << escape_json(base) << "/climate/auto/state\","
          << "\"payload_on\":\"ON\",\"payload_off\":\"OFF\","
          << "\"availability_topic\":\"" << escape_json(base) << "/status\","
          << "\"device\":" << dev << "}";
        msgs.push_back({"homeassistant/switch/irhub_" + device_id + "_autoclimate/config", p.str()});
    }

    // 4. Universal AC Climate Entity
    {
        std::ostringstream p;
        p << "{\"name\":\"IR Smart AC\",\"unique_id\":\"irhub_" << escape_json(device_id) << "_ac\","
          << "\"modes\":[\"off\",\"cool\",\"heat\",\"dry\",\"fan_only\"],"
          << "\"mode_command_topic\":\"" << escape_json(base) << "/ac/mode/set\","
          << "\"temperature_command_topic\":\"" << escape_json(base) << "/ac/temp/set\","
          << "\"current_temperature_topic\":\"" << escape_json(base) << "/sensors\","
          << "\"current_temperature_template\":\"{{ value_json.temperature_c }}\","
          << "\"min_temp\":16,\"max_temp\":30,\"temp_step\":1,"
          << "\"availability_topic\":\"" << escape_json(base) << "/status\","
          << "\"device\":" << dev << "}";
        msgs.push_back({"homeassistant/climate/irhub_" + device_id + "_ac/config", p.str()});
    }

    // 5. Learned IR Buttons
    for (const auto& btn : button_ids) {
        std::ostringstream p;
        p << "{\"name\":\"IR Key " << escape_json(btn) << "\",\"unique_id\":\"irhub_" << escape_json(device_id)
          << "_btn_" << escape_json(btn) << "\","
          << "\"command_topic\":\"" << escape_json(base) << "/ir/button/" << escape_json(btn) << "\","
          << "\"payload_press\":\"PRESS\","
          << "\"availability_topic\":\"" << escape_json(base) << "/status\","
          << "\"device\":" << dev << "}";
        msgs.push_back({"homeassistant/button/irhub_" + device_id + "_btn_" + btn + "/config", p.str()});
    }

    // 6. Scene Macros
    for (const auto& m : macros) {
        std::ostringstream p;
        p << "{\"name\":\"Scene " << escape_json(m.name) << "\",\"unique_id\":\"irhub_" << escape_json(device_id)
          << "_macro_" << escape_json(m.id) << "\","
          << "\"command_topic\":\"" << escape_json(base) << "/macro/" << escape_json(m.id) << "/run\","
          << "\"payload_press\":\"RUN\","
          << "\"availability_topic\":\"" << escape_json(base) << "/status\","
          << "\"device\":" << dev << "}";
        msgs.push_back({"homeassistant/button/irhub_" + device_id + "_macro_" + m.id + "/config", p.str()});
    }

    return msgs;
}

}  // namespace irhub
