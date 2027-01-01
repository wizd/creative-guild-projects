#include "trickle_monitor.hpp"

#include <algorithm>

namespace dockpower {

TrickleMonitor::TrickleMonitor(TrickleConfig cfg) : cfg_(cfg) {}

void TrickleMonitor::reset_port(int port_idx) {
    if (port_idx < 0 || port_idx >= kPortCount) return;
    states_[port_idx] = TrickleStatus{};
    full_notified_[port_idx] = false;
}

void TrickleMonitor::reset_all() {
    for (int i = 0; i < kPortCount; ++i) reset_port(i);
}

TrickleStatus TrickleMonitor::update_port(int port_idx,
                                          const PortReading& reading,
                                          const PortPolicy& policy,
                                          uint32_t dt_s) {
    if (port_idx < 0 || port_idx >= kPortCount) return TrickleStatus{};
    auto& st = states_[port_idx];
    st.newly_full_event = false;

    if (!reading.connected || (!st.cutoff_requested && reading.current_a < cfg_.unplug_current_a && reading.power_w < 0.2f)) {
        reset_port(port_idx);
        return states_[port_idx];
    }

    if (st.phase == ChargePhase::PROTECT_CUTOFF) {
        st.cutoff_requested = policy.battery_protect_cutoff;
        if (!policy.battery_protect_cutoff) {
            st.phase = ChargePhase::TRICKLE_FULL;
        }
        return st;
    }

    if (reading.power_w > st.peak_power_w) {
        st.peak_power_w = reading.power_w;
    }

    if (st.peak_power_w < cfg_.fast_charge_min_w) {
        st.phase = (reading.power_w > 0.5f) ? ChargePhase::NEGOTIATING : ChargePhase::IDLE;
        return st;
    }

    if (reading.power_w <= cfg_.trickle_max_w) {
        st.trickle_elapsed_s += dt_s;
        if (st.trickle_elapsed_s >= cfg_.trickle_confirm_s) {
            if (!full_notified_[port_idx]) {
                st.newly_full_event = true;
                full_notified_[port_idx] = true;
            }
            if (policy.battery_protect_cutoff) {
                st.phase = ChargePhase::PROTECT_CUTOFF;
                st.cutoff_requested = true;
            } else {
                st.phase = ChargePhase::TRICKLE_FULL;
            }
        } else {
            st.phase = ChargePhase::TAPER;
        }
    } else if (reading.power_w <= st.peak_power_w * cfg_.taper_ratio_of_peak) {
        st.phase = ChargePhase::TAPER;
        st.trickle_elapsed_s = 0;
    } else {
        st.phase = ChargePhase::FAST_CHARGE;
        st.trickle_elapsed_s = 0;
        full_notified_[port_idx] = false;
    }

    return st;
}

} // namespace dockpower
