#include "energy_meter.hpp"

namespace minipsu {

void EnergyMeter::reset() {
    initialized_ = false;
    last_ts_ms_ = 0;
    last_i_ma_ = 0.0;
    last_p_mw_ = 0.0;
    total_mah_ = 0.0;
    total_wh_ = 0.0;
}

void EnergyMeter::update(uint32_t timestamp_ms, uint16_t v_out_mv, int16_t i_out_ma, bool output_enabled) {
    if (!output_enabled || i_out_ma <= 0) {
        initialized_ = true;
        last_ts_ms_ = timestamp_ms;
        last_i_ma_ = 0.0;
        last_p_mw_ = 0.0;
        return;
    }

    const double cur_i = static_cast<double>(i_out_ma);
    const double cur_p = (static_cast<double>(v_out_mv) * static_cast<double>(i_out_ma)) / 1000.0;

    if (!initialized_) {
        initialized_ = true;
        last_ts_ms_ = timestamp_ms;
        last_i_ma_ = cur_i;
        last_p_mw_ = cur_p;
        return;
    }

    if (timestamp_ms > last_ts_ms_) {
        const uint32_t dt_ms = timestamp_ms - last_ts_ms_;
        // Guard against huge timestamp jumps (> 10 s) on clock wrap/resume
        if (dt_ms <= 10000u) {
            const double dt_hours = static_cast<double>(dt_ms) / 3600000.0;
            // Trapezoidal integration
            total_mah_ += 0.5 * (last_i_ma_ + cur_i) * dt_hours;
            total_wh_ += 0.5 * (last_p_mw_ + cur_p) * dt_hours / 1000.0;
        }
    }

    last_ts_ms_ = timestamp_ms;
    last_i_ma_ = cur_i;
    last_p_mw_ = cur_p;
}

}  // namespace minipsu
