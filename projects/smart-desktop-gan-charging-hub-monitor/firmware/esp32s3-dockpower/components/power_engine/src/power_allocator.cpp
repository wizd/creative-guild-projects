#include "power_allocator.hpp"

#include <algorithm>
#include <cmath>

namespace dockpower {

namespace {
constexpr float kMinActivePortW = 5.0f;
constexpr float kHysteresisDeltaW = 5.0f;
} // namespace

PowerAllocator::PowerAllocator() = default;

void PowerAllocator::reset() {
    prev_limit_w_.fill(0.0f);
    prev_connected_.fill(false);
}

void PowerAllocator::set_mode(AllocationMode mode) {
    if (mode_ != mode) {
        mode_ = mode;
        prev_limit_w_.fill(0.0f);
    }
}

void PowerAllocator::set_priority_port(int port_index) {
    if (port_index >= 0 && port_index < kPortCount) {
        priority_port_ = port_index;
    }
}

float PowerAllocator::clamp_port_cap(float raw_w, float mode_port_cap_w, float user_max_w) {
    const float ceiling = std::min({kMaxSinglePortPowerW, mode_port_cap_w, std::max(0.0f, user_max_w)});
    return std::clamp(raw_w, 0.0f, ceiling);
}

void PowerAllocator::normalize_to_budget(std::array<float, kPortCount>& alloc,
                                         const std::array<float, kPortCount>& mins,
                                         float budget_w) {
    float total = 0.0f;
    for (float v : alloc) total += v;
    if (total <= budget_w + 1e-4f || total <= 1e-4f) return;

    float min_sum = 0.0f;
    for (int i = 0; i < kPortCount; ++i) {
        if (alloc[i] > 0.0f) min_sum += std::min(alloc[i], mins[i]);
    }

    if (budget_w <= min_sum) {
        const float ratio = budget_w / total;
        for (float& v : alloc) v = std::floor(v * ratio * 10.0f) / 10.0f;
        return;
    }

    const float reducible_total = total - min_sum;
    const float target_reducible = budget_w - min_sum;
    const float scale = target_reducible / std::max(reducible_total, 1e-4f);
    for (int i = 0; i < kPortCount; ++i) {
        if (alloc[i] > mins[i]) {
            alloc[i] = mins[i] + (alloc[i] - mins[i]) * scale;
        }
        alloc[i] = std::floor(alloc[i] * 10.0f) / 10.0f;
    }
}

AllocationDecision PowerAllocator::compute(
    float input_voltage_v,
    const ThermalDecision& thermal,
    const std::array<PortPolicy, kPortCount>& policies,
    const std::array<PortReading, kPortCount>& readings,
    const std::array<bool, kPortCount>& protect_cutoffs) {

    AllocationDecision out{};
    out.input_voltage_ok = (input_voltage_v >= kInputMinVoltageV && input_voltage_v <= kInputMaxVoltageV);

    if (!out.input_voltage_ok || thermal.emergency_cutoff || thermal.thermal_budget_w <= 0.0f) {
        out.effective_total_cap_w = 0.0f;
        for (int i = 0; i < kPortCount; ++i) {
            out.limit_w[i] = 0.0f;
            out.output_enable[i] = false;
            prev_limit_w_[i] = 0.0f;
            prev_connected_[i] = readings[i].connected;
        }
        out.renegotiation_triggered = true;
        return out;
    }

    const float mode_total_cap = (mode_ == AllocationMode::NIGHT_QUIET) ? kNightTotalPowerW : kMaxTotalPowerW;
    const float mode_port_cap = (mode_ == AllocationMode::NIGHT_QUIET) ? kNightSinglePortPowerW : kMaxSinglePortPowerW;
    const float total_budget = std::min(mode_total_cap, thermal.thermal_budget_w);
    out.effective_total_cap_w = total_budget;

    std::array<bool, kPortCount> active{};
    std::array<float, kPortCount> port_ceiling{};
    std::array<float, kPortCount> requested{};
    std::array<float, kPortCount> mins{};
    int active_count = 0;

    for (int i = 0; i < kPortCount; ++i) {
        const bool can_run = policies[i].enabled && !protect_cutoffs[i] && readings[i].connected;
        active[i] = can_run;
        port_ceiling[i] = clamp_port_cap(kMaxSinglePortPowerW, mode_port_cap, policies[i].user_max_w);
        if (can_run && port_ceiling[i] >= kMinActivePortW) {
            ++active_count;
            const float req = (readings[i].requested_max_w > 0.1f)
                                  ? readings[i].requested_max_w
                                  : std::max(readings[i].power_w * 1.25f, kMinActivePortW);
            requested[i] = std::min(req, port_ceiling[i]);
            mins[i] = std::min(kMinActivePortW, port_ceiling[i]);
        } else {
            active[i] = false;
            requested[i] = 0.0f;
            mins[i] = 0.0f;
        }
    }

    if (active_count == 0) {
        for (int i = 0; i < kPortCount; ++i) {
            out.limit_w[i] = 0.0f;
            out.output_enable[i] = policies[i].enabled && !protect_cutoffs[i];
            prev_limit_w_[i] = 0.0f;
            prev_connected_[i] = readings[i].connected;
        }
        return out;
    }

    std::array<float, kPortCount> target{0.0f, 0.0f, 0.0f, 0.0f};

    if (mode_ == AllocationMode::SINGLE_PORT_PRIORITY_100W) {
        float remaining = total_budget;
        if (active[priority_port_]) {
            const float prio_w = std::min({port_ceiling[priority_port_], requested[priority_port_], remaining});
            target[priority_port_] = prio_w;
            remaining = std::max(0.0f, remaining - prio_w);
        }
        float other_req = 0.0f;
        for (int i = 0; i < kPortCount; ++i) {
            if (i != priority_port_ && active[i]) other_req += requested[i];
        }
        for (int i = 0; i < kPortCount; ++i) {
            if (i == priority_port_ || !active[i]) continue;
            if (other_req <= remaining) {
                target[i] = requested[i];
            } else if (other_req > 1e-4f) {
                target[i] = std::min(port_ceiling[i], remaining * (requested[i] / other_req));
            }
        }
        normalize_to_budget(target, mins, total_budget);
    } else {
        // AI_DYNAMIC_BALANCE and NIGHT_QUIET:
        // Blend requested capability with real-time measured load so trickle/light ports
        // dynamically donate unused wattage to heavy fast-charging laptops/tablets.
        std::array<float, kPortCount> desired{};
        float desired_sum = 0.0f;
        for (int i = 0; i < kPortCount; ++i) {
            if (!active[i]) continue;
            float d = requested[i];
            if (readings[i].power_w > 0.1f) {
                // Keep 20% headroom above measured load (min 5W), capped by requested capability
                const float load_driven = std::max(readings[i].power_w * 1.20f + 2.0f, mins[i]);
                d = std::min(requested[i], std::max(load_driven, requested[i] * 0.35f));
            }
            desired[i] = std::min(port_ceiling[i], d);
            desired_sum += desired[i];
        }

        if (desired_sum <= total_budget) {
            target = desired;
            // Distribute leftover budget to ports that still have room up to requested[i]
            float surplus = total_budget - desired_sum;
            float extra_need = 0.0f;
            for (int i = 0; i < kPortCount; ++i) {
                if (active[i]) extra_need += std::max(0.0f, requested[i] - target[i]);
            }
            if (surplus > 0.1f && extra_need > 0.1f) {
                const float fill_ratio = std::min(1.0f, surplus / extra_need);
                for (int i = 0; i < kPortCount; ++i) {
                    if (active[i]) {
                        target[i] += std::max(0.0f, requested[i] - target[i]) * fill_ratio;
                    }
                }
            }
        } else {
            for (int i = 0; i < kPortCount; ++i) {
                if (active[i]) {
                    target[i] = std::min(port_ceiling[i], total_budget * (desired[i] / desired_sum));
                }
            }
        }
        normalize_to_budget(target, mins, total_budget);
    }

    // Apply anti-flapping hysteresis when connection topology is unchanged and previous limits still fit budget
    bool topology_changed = false;
    float prev_sum = 0.0f;
    bool prev_valid = true;
    for (int i = 0; i < kPortCount; ++i) {
        if (prev_connected_[i] != active[i]) topology_changed = true;
        if (active[i]) {
            if (prev_limit_w_[i] <= 0.0f || prev_limit_w_[i] > port_ceiling[i] + 0.05f) prev_valid = false;
            prev_sum += prev_limit_w_[i];
        }
    }

    bool apply_new = topology_changed || !prev_valid || (prev_sum > total_budget + 0.05f);
    if (!apply_new) {
        for (int i = 0; i < kPortCount; ++i) {
            if (std::fabs(target[i] - prev_limit_w_[i]) >= kHysteresisDeltaW) {
                apply_new = true;
                break;
            }
        }
    }

    for (int i = 0; i < kPortCount; ++i) {
        out.output_enable[i] = policies[i].enabled && !protect_cutoffs[i];
        if (!active[i]) {
            out.limit_w[i] = 0.0f;
        } else {
            out.limit_w[i] = apply_new ? std::floor(target[i] * 10.0f) / 10.0f : prev_limit_w_[i];
        }
        prev_limit_w_[i] = out.limit_w[i];
        prev_connected_[i] = active[i];
    }
    out.renegotiation_triggered = apply_new;
    return out;
}

} // namespace dockpower
