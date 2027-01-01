#pragma once

#include "dockpower_types.hpp"

namespace dockpower {

struct ThermalThresholds {
    float stage1_enter_c = 65.0f;
    float stage1_exit_c = 62.0f;
    float stage2_enter_c = 75.0f;
    float stage2_exit_c = 72.0f;
    float critical_enter_c = 85.0f;
    float critical_exit_c = 60.0f;
    float fan_fault_offset_c = 10.0f;
    uint32_t fan_stall_timeout_ms = 5000;
};

class ThermalManager {
public:
    explicit ThermalManager(ThermalThresholds cfg = ThermalThresholds{});

    void reset();
    ThermalDecision update(const ThermalInput& input, AllocationMode mode);
    ThermalStage stage() const { return stage_; }

private:
    ThermalThresholds cfg_;
    ThermalStage stage_ = ThermalStage::NORMAL;
    float last_pwm_pct_ = 0.0f;
    uint32_t stall_accum_ms_ = 0;

    static bool is_valid_ntc(float temp_c);
    static float compute_fan_pwm(float max_temp_c, ThermalStage stage, AllocationMode mode);
};

} // namespace dockpower
