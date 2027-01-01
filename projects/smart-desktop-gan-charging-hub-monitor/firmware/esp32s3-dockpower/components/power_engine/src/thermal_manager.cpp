#include "thermal_manager.hpp"

#include <algorithm>
#include <cmath>

namespace dockpower {

ThermalManager::ThermalManager(ThermalThresholds cfg) : cfg_(cfg) {}

void ThermalManager::reset() {
    stage_ = ThermalStage::NORMAL;
    last_pwm_pct_ = 0.0f;
    stall_accum_ms_ = 0;
}

bool ThermalManager::is_valid_ntc(float temp_c) {
    return std::isfinite(temp_c) && temp_c >= -20.0f && temp_c <= 135.0f;
}

float ThermalManager::compute_fan_pwm(float max_temp_c, ThermalStage stage, AllocationMode mode) {
    float pwm = 0.0f;
    if (stage == ThermalStage::CRITICAL_SHUTDOWN || stage == ThermalStage::DERATE_STAGE2) {
        return 100.0f;
    }
    if (stage == ThermalStage::DERATE_STAGE1) {
        pwm = 75.0f + std::clamp((max_temp_c - 65.0f) * 2.5f, 0.0f, 25.0f);
    } else if (max_temp_c >= 40.0f) {
        pwm = 20.0f + (max_temp_c - 40.0f) * (50.0f / 25.0f);
    }
    pwm = std::clamp(pwm, 0.0f, 100.0f);
    if (mode == AllocationMode::NIGHT_QUIET && stage == ThermalStage::NORMAL) {
        pwm = std::min(pwm, kNightMaxFanPwmPct);
    }
    return pwm;
}

ThermalDecision ThermalManager::update(const ThermalInput& input, AllocationMode mode) {
    ThermalDecision out{};

    const bool ab_ok = is_valid_ntc(input.temp_buck_ab_c);
    const bool cd_ok = is_valid_ntc(input.temp_buck_cd_c);
    out.ntc_fault = (!ab_ok || !cd_ok);

    if (out.ntc_fault) {
        // Fail-safe: open/shorted thermistor forces emergency shutdown and max cooling
        stage_ = ThermalStage::CRITICAL_SHUTDOWN;
        out.stage = stage_;
        out.max_temp_c = std::max(ab_ok ? input.temp_buck_ab_c : 135.0f,
                                  cd_ok ? input.temp_buck_cd_c : 135.0f);
        out.budget_ratio = 0.0f;
        out.thermal_budget_w = 0.0f;
        out.fan_pwm_pct = 100.0f;
        out.emergency_cutoff = true;
        last_pwm_pct_ = out.fan_pwm_pct;
        return out;
    }

    const float tmax = std::max(input.temp_buck_ab_c, input.temp_buck_cd_c);
    out.max_temp_c = tmax;

    // Fan stall watchdog: if commanded >= 30% PWM but TACH < 300 RPM continuously
    if (last_pwm_pct_ >= 30.0f && input.fan_rpm < 300) {
        stall_accum_ms_ += input.dt_ms;
    } else {
        stall_accum_ms_ = 0;
    }
    out.fan_stall_fault = (stall_accum_ms_ >= cfg_.fan_stall_timeout_ms);

    const float offset = out.fan_stall_fault ? cfg_.fan_fault_offset_c : 0.0f;
    const float s1_in = cfg_.stage1_enter_c - offset;
    const float s1_out = cfg_.stage1_exit_c - offset;
    const float s2_in = cfg_.stage2_enter_c - offset;
    const float s2_out = cfg_.stage2_exit_c - offset;
    const float crit_in = cfg_.critical_enter_c - offset;
    const float crit_out = cfg_.critical_exit_c - offset;

    switch (stage_) {
        case ThermalStage::NORMAL:
            if (tmax >= crit_in) stage_ = ThermalStage::CRITICAL_SHUTDOWN;
            else if (tmax >= s2_in) stage_ = ThermalStage::DERATE_STAGE2;
            else if (tmax >= s1_in) stage_ = ThermalStage::DERATE_STAGE1;
            break;
        case ThermalStage::DERATE_STAGE1:
            if (tmax >= crit_in) stage_ = ThermalStage::CRITICAL_SHUTDOWN;
            else if (tmax >= s2_in) stage_ = ThermalStage::DERATE_STAGE2;
            else if (tmax < s1_out) stage_ = ThermalStage::NORMAL;
            break;
        case ThermalStage::DERATE_STAGE2:
            if (tmax >= crit_in) stage_ = ThermalStage::CRITICAL_SHUTDOWN;
            else if (tmax < s1_out) stage_ = ThermalStage::NORMAL;
            else if (tmax < s2_out) stage_ = ThermalStage::DERATE_STAGE1;
            break;
        case ThermalStage::CRITICAL_SHUTDOWN:
            if (tmax < crit_out) stage_ = ThermalStage::NORMAL;
            break;
    }

    out.stage = stage_;
    switch (stage_) {
        case ThermalStage::NORMAL:
            out.budget_ratio = 1.0f;
            break;
        case ThermalStage::DERATE_STAGE1:
            out.budget_ratio = 0.80f;
            break;
        case ThermalStage::DERATE_STAGE2:
            out.budget_ratio = 0.55f;
            break;
        case ThermalStage::CRITICAL_SHUTDOWN:
            out.budget_ratio = 0.0f;
            out.emergency_cutoff = true;
            break;
    }

    out.thermal_budget_w = kMaxTotalPowerW * out.budget_ratio;
    out.fan_pwm_pct = out.fan_stall_fault ? 100.0f : compute_fan_pwm(tmax, stage_, mode);
    last_pwm_pct_ = out.fan_pwm_pct;
    return out;
}

} // namespace dockpower
