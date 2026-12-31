#pragma once

#include <cstdint>

namespace zensand_hw {

/**
 * 20 kHz gamma-corrected LEDC PWM driver for the 5V warm-white COB strip (Q1 AO3400A on GPIO10).
 */
class LedPwmDimmer {
public:
    void init();
    void set_brightness(uint8_t percent, bool enabled = true);
    uint8_t brightness() const { return brightness_pct_; }
    bool enabled() const { return enabled_; }

private:
    uint8_t brightness_pct_ = 75;
    bool enabled_ = true;
};

}  // namespace zensand_hw
