#pragma once

#include "ir_protocols.hpp"

#include <cstdint>
#include <functional>
#include <string>
#include <vector>

namespace irhub {

struct MacroStep {
    std::string label;
    IrFrame frame;
    uint32_t delay_after_ms{300};
};

struct SceneMacro {
    std::string id;
    std::string name;
    bool schedule_enabled{false};
    uint8_t schedule_hour{20};
    uint8_t schedule_minute{0};
    std::vector<MacroStep> steps;
};

struct PendingTx {
    uint64_t execute_at_ms{0};
    std::string macro_id;
    std::string step_label;
    IrFrame frame;
};

class MacroScheduler {
public:
    using TxCallback = std::function<void(const IrFrame&, const std::string& label)>;

    void register_macro(SceneMacro macro);
    bool trigger_macro(const std::string& macro_id, uint64_t now_ms);
    size_t tick(uint64_t now_ms, const TxCallback& on_tx);

    // Check HH:MM schedule (fires at most once per minute)
    size_t check_daily_schedule(uint8_t hour, uint8_t minute, uint64_t now_ms);

    const std::vector<SceneMacro>& macros() const { return macros_; }
    size_t pending_count() const { return queue_.size(); }

private:
    std::vector<SceneMacro> macros_;
    std::vector<PendingTx> queue_;
    int last_schedule_minute_key_{-1};
};

enum class ClimateAction : uint8_t {
    NONE = 0,
    COOL_ON,
    AC_OFF
};

struct ClimateRule {
    bool enabled{true};
    float cool_on_temp_c{27.5f};
    float cool_off_temp_c{24.0f};
    uint32_t cooldown_ms{300000};  // 5 minutes anti-short-cycling guard
    IrFrame cool_on_frame;
    IrFrame ac_off_frame;
};

class ClimateAutomationEngine {
public:
    explicit ClimateAutomationEngine(ClimateRule rule);
    void update_rule(const ClimateRule& rule);
    const ClimateRule& rule() const { return rule_; }
    bool ac_is_cooling() const { return ac_cooling_; }

    ClimateAction evaluate(float temp_c, uint64_t now_ms, IrFrame* out_frame = nullptr);

private:
    ClimateRule rule_;
    bool ac_cooling_{false};
    bool has_triggered_{false};
    uint64_t last_action_ms_{0};
};

struct HaDiscoveryMessage {
    std::string topic;
    std::string payload_json;
};

class HaDiscoveryBuilder {
public:
    static std::vector<HaDiscoveryMessage> build_all(
        const std::string& device_id,
        const std::string& device_name,
        const std::string& sw_version,
        const std::vector<std::string>& button_ids,
        const std::vector<SceneMacro>& macros);

private:
    static std::string escape_json(const std::string& s);
    static std::string device_block(const std::string& device_id, const std::string& device_name, const std::string& sw_version);
};

}  // namespace irhub
