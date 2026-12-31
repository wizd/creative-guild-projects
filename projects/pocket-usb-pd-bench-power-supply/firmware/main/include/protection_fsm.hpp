#pragma once

#include <cstdint>
#include "minipsu_types.hpp"

namespace minipsu {

class ProtectionFsm {
public:
    ProtectionFsm();

    // User / Host control inputs
    void set_targets(uint16_t v_mv, uint16_t i_ma, int8_t preset_index = -1);
    bool request_output(bool enable);
    void trigger_physical_estop();
    bool clear_faults(const SensorReading& latest_sensor);

    // 50 Hz periodic tick
    void step(const SensorReading& sensor);

    // State accessors
    OperatingMode mode() const { return mode_; }
    uint8_t fault_mask() const { return fault_mask_; }
    bool output_enabled() const { return output_enabled_; }
    uint16_t target_voltage_mv() const { return v_set_mv_; }
    uint16_t target_current_ma() const { return i_set_ma_; }
    int8_t active_preset() const { return active_preset_; }

private:
    uint16_t v_set_mv_ = 5000;
    uint16_t i_set_ma_ = 2000;
    int8_t active_preset_ = 1;
    bool output_enabled_ = false;
    OperatingMode mode_ = OperatingMode::kOff;
    uint8_t fault_mask_ = kFaultNone;

    uint8_t ovp_ticks_ = 0;
    uint8_t ocp_ticks_ = 0;
    uint8_t otp_ticks_ = 0;
    uint8_t uvlo_ticks_ = 0;
    uint8_t rev_ticks_ = 0;

    void latch_fault(uint8_t flag);
    void reset_counters();
};

}  // namespace minipsu
