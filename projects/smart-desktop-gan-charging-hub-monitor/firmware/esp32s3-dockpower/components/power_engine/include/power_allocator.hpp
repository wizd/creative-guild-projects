#pragma once

#include "dockpower_types.hpp"

namespace dockpower {

class PowerAllocator {
public:
    PowerAllocator();

    void reset();
    void set_mode(AllocationMode mode);
    AllocationMode mode() const { return mode_; }

    void set_priority_port(int port_index);
    int priority_port() const { return priority_port_; }

    AllocationDecision compute(
        float input_voltage_v,
        const ThermalDecision& thermal,
        const std::array<PortPolicy, kPortCount>& policies,
        const std::array<PortReading, kPortCount>& readings,
        const std::array<bool, kPortCount>& protect_cutoffs);

private:
    AllocationMode mode_ = AllocationMode::AI_DYNAMIC_BALANCE;
    int priority_port_ = 0;
    std::array<float, kPortCount> prev_limit_w_{0.0f, 0.0f, 0.0f, 0.0f};
    std::array<bool, kPortCount> prev_connected_{false, false, false, false};

    static float clamp_port_cap(float raw_w, float mode_port_cap_w, float user_max_w);
    static void normalize_to_budget(std::array<float, kPortCount>& alloc,
                                    const std::array<float, kPortCount>& mins,
                                    float budget_w);
};

} // namespace dockpower
