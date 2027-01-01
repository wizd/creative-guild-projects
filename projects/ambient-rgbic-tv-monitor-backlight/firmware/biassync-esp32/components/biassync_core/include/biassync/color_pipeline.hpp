#pragma once

#include "biassync/types.hpp"
#include <array>
#include <cstddef>
#include <cstdint>

namespace biassync {

class ColorPipeline {
public:
    explicit ColorPipeline(float gamma = 2.2f);

    void set_gamma(float gamma);
    void set_white_balance(float r_gain, float g_gain, float b_gain);
    void set_brightness(uint8_t brightness);
    void set_strip_type(StripType type);
    void set_power_budget(const PowerBudget& budget);

    uint8_t apply_gamma(uint8_t linear) const;
    Rgb apply_calibration(Rgb in) const;
    Rgbw to_rgbw(Rgb calibrated) const;

    // Applies calibration + brightness + dual-channel & total software current limiting,
    // then packs wire-order bytes (GRB for WS2812B, GRBW for SK6812) into ch_a_wire / ch_b_wire.
    FrameTelemetry process_frame(
        const Rgb* pixels,
        size_t total_count,
        size_t ch_a_count,
        uint8_t* ch_a_wire,
        size_t ch_a_wire_cap,
        uint8_t* ch_b_wire,
        size_t ch_b_wire_cap) const;

    float gamma() const { return gamma_; }
    uint8_t brightness() const { return brightness_; }
    StripType strip_type() const { return strip_type_; }
    const PowerBudget& power_budget() const { return budget_; }

    // Reference D65 6500K bias white color (calibrated for neutral wall reflection)
    static constexpr Rgb kD65BiasWhite{255, 244, 232};

private:
    void rebuild_lut();
    uint32_t estimate_strip_ma(const Rgbw* leds, size_t count) const;

    float gamma_ = 2.2f;
    float r_gain_ = 1.0f;
    float g_gain_ = 0.96f;
    float b_gain_ = 0.91f;
    uint8_t brightness_ = 200;
    StripType strip_type_ = StripType::SK6812_GRBW;
    PowerBudget budget_{};
    std::array<uint8_t, 256> gamma_lut_{};
};

}  // namespace biassync
