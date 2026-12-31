#pragma once

#include <cstdint>

namespace minipsu {

class EnergyMeter {
public:
    void reset();
    void update(uint32_t timestamp_ms, uint16_t v_out_mv, int16_t i_out_ma, bool output_enabled);

    double mah() const { return total_mah_; }
    double wh() const { return total_wh_; }

private:
    bool initialized_ = false;
    uint32_t last_ts_ms_ = 0;
    double last_i_ma_ = 0.0;
    double last_p_mw_ = 0.0;
    double total_mah_ = 0.0;
    double total_wh_ = 0.0;
};

}  // namespace minipsu
