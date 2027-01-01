#pragma once

#include "dockpower_types.hpp"

namespace dockpower {

struct TrickleConfig {
    float fast_charge_min_w = 10.0f;
    float taper_ratio_of_peak = 0.45f;
    float trickle_max_w = 3.5f;
    float unplug_current_a = 0.03f;
    uint32_t trickle_confirm_s = 120;
};

class TrickleMonitor {
public:
    explicit TrickleMonitor(TrickleConfig cfg = TrickleConfig{});

    void reset_port(int port_idx);
    void reset_all();

    TrickleStatus update_port(int port_idx,
                              const PortReading& reading,
                              const PortPolicy& policy,
                              uint32_t dt_s);

    const TrickleStatus& status(int port_idx) const { return states_[port_idx]; }

private:
    TrickleConfig cfg_;
    std::array<TrickleStatus, kPortCount> states_{};
    std::array<bool, kPortCount> full_notified_{false, false, false, false};
};

} // namespace dockpower
