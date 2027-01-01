#pragma once

#include <array>
#include <cstdint>

namespace dockpower {

constexpr int kPortCount = 4;
constexpr float kMaxTotalPowerW = 140.0f;
constexpr float kMaxSinglePortPowerW = 100.0f;
constexpr float kNightTotalPowerW = 65.0f;
constexpr float kNightSinglePortPowerW = 45.0f;
constexpr float kNightMaxFanPwmPct = 35.0f;
constexpr float kInputMinVoltageV = 21.5f;
constexpr float kInputMaxVoltageV = 30.0f;

enum class AllocationMode : uint8_t {
    AI_DYNAMIC_BALANCE = 0,
    SINGLE_PORT_PRIORITY_100W = 1,
    NIGHT_QUIET = 2,
};

enum class ThermalStage : uint8_t {
    NORMAL = 0,
    DERATE_STAGE1 = 1,     // >= 65 C -> 80% (112 W)
    DERATE_STAGE2 = 2,     // >= 75 C -> 55% (77 W)
    CRITICAL_SHUTDOWN = 3, // >= 85 C -> 0% (0 W)
};

enum class ChargePhase : uint8_t {
    IDLE = 0,
    NEGOTIATING = 1,
    FAST_CHARGE = 2,
    TAPER = 3,
    TRICKLE_FULL = 4,
    PROTECT_CUTOFF = 5,
};

enum class PdProtocol : uint8_t {
    NONE = 0,
    USB_5V = 1,
    QC = 2,
    PD_3_0 = 3,
    PPS = 4,
};

struct PortPolicy {
    bool enabled = true;
    float user_max_w = kMaxSinglePortPowerW;
    bool battery_protect_cutoff = false;
};

struct PortReading {
    bool connected = false;
    float voltage_v = 0.0f;
    float current_a = 0.0f;
    float power_w = 0.0f;
    float requested_max_w = 0.0f;
    PdProtocol protocol = PdProtocol::NONE;
};

struct AllocationDecision {
    std::array<float, kPortCount> limit_w{0.0f, 0.0f, 0.0f, 0.0f};
    std::array<bool, kPortCount> output_enable{false, false, false, false};
    float effective_total_cap_w = 0.0f;
    bool input_voltage_ok = true;
    bool renegotiation_triggered = false;
};

struct ThermalInput {
    float temp_buck_ab_c = 25.0f;
    float temp_buck_cd_c = 25.0f;
    uint16_t fan_rpm = 0;
    uint32_t dt_ms = 1000;
};

struct ThermalDecision {
    ThermalStage stage = ThermalStage::NORMAL;
    float max_temp_c = 25.0f;
    float budget_ratio = 1.0f;
    float thermal_budget_w = kMaxTotalPowerW;
    float fan_pwm_pct = 0.0f;
    bool ntc_fault = false;
    bool fan_stall_fault = false;
    bool emergency_cutoff = false;
};

struct TrickleStatus {
    ChargePhase phase = ChargePhase::IDLE;
    float peak_power_w = 0.0f;
    uint32_t trickle_elapsed_s = 0;
    bool newly_full_event = false;
    bool cutoff_requested = false;
};

} // namespace dockpower
