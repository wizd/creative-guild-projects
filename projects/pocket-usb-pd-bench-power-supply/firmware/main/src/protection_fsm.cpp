#include "protection_fsm.hpp"

#include <algorithm>
#include "minipsu_config.hpp"
#include "preset_manager.hpp"

namespace minipsu {

ProtectionFsm::ProtectionFsm() = default;

void ProtectionFsm::set_targets(uint16_t v_mv, uint16_t i_ma, int8_t preset_index) {
    v_set_mv_ = PresetManager::clamp_voltage(v_mv);
    i_set_ma_ = PresetManager::clamp_current(i_ma);
    active_preset_ = (preset_index >= 0 && preset_index < 5) ? preset_index : -1;
}

bool ProtectionFsm::request_output(bool enable) {
    if (!enable) {
        output_enabled_ = false;
        reset_counters();
        if (fault_mask_ == kFaultNone) {
            mode_ = OperatingMode::kOff;
        }
        return true;
    }

    // Refuse enabling output while any latched fault remains uncleared
    if (fault_mask_ != kFaultNone) {
        output_enabled_ = false;
        mode_ = OperatingMode::kFault;
        return false;
    }

    output_enabled_ = true;
    mode_ = OperatingMode::kCv;
    reset_counters();
    return true;
}

void ProtectionFsm::trigger_physical_estop() {
    // Immediate zero-latency hardware emergency cutoff (no debounce!)
    latch_fault(kFaultEstop);
}

bool ProtectionFsm::clear_faults(const SensorReading& latest_sensor) {
    // Verify live telemetry is safely within operating envelope before clearing
    if (latest_sensor.v_in_mv < kMinInputUvloMv) {
        return false;
    }
    if (latest_sensor.temp_deci_c > kOtpResetDeciC) {
        return false;
    }
    if (latest_sensor.i_out_ma < kReverseCurrentMa) {
        return false;
    }
    fault_mask_ = kFaultNone;
    output_enabled_ = false;
    mode_ = OperatingMode::kOff;
    reset_counters();
    return true;
}

void ProtectionFsm::step(const SensorReading& sensor) {
    // 1. Input UVLO check (active regardless of output state)
    if (sensor.v_in_mv < kMinInputUvloMv) {
        if (++uvlo_ticks_ >= kFaultDebounceTicks) {
            latch_fault(kFaultUvlo);
        }
    } else {
        uvlo_ticks_ = 0;
    }

    // 2. Over-temperature protection (OTP)
    if (sensor.temp_deci_c >= kOtpTripDeciC) {
        if (++otp_ticks_ >= kFaultDebounceTicks) {
            latch_fault(kFaultOtp);
        }
    } else {
        otp_ticks_ = 0;
    }

    // 3. Reverse-current / anti-backfeed protection
    if (sensor.i_out_ma <= kReverseCurrentMa) {
        if (++rev_ticks_ >= kFaultDebounceTicks) {
            latch_fault(kFaultRevCurrent);
        }
    } else {
        rev_ticks_ = 0;
    }

    if (fault_mask_ != kFaultNone) {
        output_enabled_ = false;
        mode_ = OperatingMode::kFault;
        return;
    }

    if (!output_enabled_) {
        mode_ = OperatingMode::kOff;
        ovp_ticks_ = 0;
        ocp_ticks_ = 0;
        return;
    }

    // 4. Over-voltage protection (tracking + hard ceiling)
    const uint16_t ovp_limit_mv = std::min<uint16_t>(
        kHardOvpMv, static_cast<uint16_t>(v_set_mv_ + kTrackingOvpMarginMv));
    if (sensor.v_out_mv >= ovp_limit_mv) {
        if (++ovp_ticks_ >= kFaultDebounceTicks) {
            latch_fault(kFaultOvp);
            return;
        }
    } else {
        ovp_ticks_ = 0;
    }

    // 5. Over-current fault protection (above CC regulation headroom or hard ceiling)
    const uint16_t ocp_limit_ma = std::min<uint16_t>(
        kHardOcpMa, static_cast<uint16_t>(i_set_ma_ + kTrackingOcpMarginMa));
    if (sensor.i_out_ma >= static_cast<int16_t>(ocp_limit_ma)) {
        if (++ocp_ticks_ >= kFaultDebounceTicks) {
            latch_fault(kFaultOcp);
            return;
        }
    } else {
        ocp_ticks_ = 0;
    }

    // 6. CV vs CC operating mode classification
    const bool near_current_limit =
        sensor.i_out_ma >= static_cast<int16_t>((static_cast<uint32_t>(i_set_ma_) * 97u) / 100u);
    const bool voltage_drooped = (v_set_mv_ > 150) && (sensor.v_out_mv + 120u < v_set_mv_);
    if (sensor.hw_cc_active || (near_current_limit && voltage_drooped)) {
        mode_ = OperatingMode::kCc;
    } else {
        mode_ = OperatingMode::kCv;
    }
}

void ProtectionFsm::latch_fault(uint8_t flag) {
    fault_mask_ = static_cast<uint8_t>(fault_mask_ | flag);
    output_enabled_ = false;
    mode_ = OperatingMode::kFault;
}

void ProtectionFsm::reset_counters() {
    ovp_ticks_ = 0;
    ocp_ticks_ = 0;
    otp_ticks_ = 0;
    uvlo_ticks_ = 0;
    rev_ticks_ = 0;
}

}  // namespace minipsu
