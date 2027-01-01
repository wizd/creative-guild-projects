#include "biassync/color_pipeline.hpp"

#include <algorithm>
#include <cmath>

namespace biassync {

ColorPipeline::ColorPipeline(float gamma) : gamma_(gamma) {
    rebuild_lut();
}

void ColorPipeline::set_gamma(float gamma) {
    gamma_ = std::clamp(gamma, 1.0f, 3.5f);
    rebuild_lut();
}

void ColorPipeline::set_white_balance(float r_gain, float g_gain, float b_gain) {
    r_gain_ = std::clamp(r_gain, 0.1f, 1.0f);
    g_gain_ = std::clamp(g_gain, 0.1f, 1.0f);
    b_gain_ = std::clamp(b_gain, 0.1f, 1.0f);
}

void ColorPipeline::set_brightness(uint8_t brightness) {
    brightness_ = brightness;
}

void ColorPipeline::set_strip_type(StripType type) {
    strip_type_ = type;
}

void ColorPipeline::set_power_budget(const PowerBudget& budget) {
    budget_ = budget;
}

void ColorPipeline::rebuild_lut() {
    for (int i = 0; i < 256; ++i) {
        const float norm = static_cast<float>(i) / 255.0f;
        const float corrected = std::pow(norm, gamma_);
        const int out = static_cast<int>(std::lround(corrected * 255.0f));
        gamma_lut_[i] = static_cast<uint8_t>(std::clamp(out, 0, 255));
    }
}

uint8_t ColorPipeline::apply_gamma(uint8_t linear) const {
    return gamma_lut_[linear];
}

Rgb ColorPipeline::apply_calibration(Rgb in) const {
    const auto scale_u8 = [](uint8_t v, float g) -> uint8_t {
        const int scaled = static_cast<int>(std::lround(static_cast<float>(v) * g));
        return static_cast<uint8_t>(std::clamp(scaled, 0, 255));
    };
    const uint8_t r = apply_gamma(scale_u8(in.r, r_gain_));
    const uint8_t g = apply_gamma(scale_u8(in.g, g_gain_));
    const uint8_t b = apply_gamma(scale_u8(in.b, b_gain_));
    return Rgb{r, g, b};
}

Rgbw ColorPipeline::to_rgbw(Rgb calibrated) const {
    if (strip_type_ == StripType::WS2812B_GRB) {
        return Rgbw{calibrated.r, calibrated.g, calibrated.b, 0};
    }
    // Extract common neutral white into dedicated SK6812 W die for higher CRI & lower current
    const uint8_t w = std::min({calibrated.r, calibrated.g, calibrated.b});
    return Rgbw{
        static_cast<uint8_t>(calibrated.r - w),
        static_cast<uint8_t>(calibrated.g - w),
        static_cast<uint8_t>(calibrated.b - w),
        w,
    };
}

uint32_t ColorPipeline::estimate_strip_ma(const Rgbw* leds, size_t count) const {
    uint64_t sum_channel_duty = 0;
    for (size_t i = 0; i < count; ++i) {
        sum_channel_duty += leds[i].r + leds[i].g + leds[i].b + leds[i].w;
    }
    const uint32_t dynamic_ma = static_cast<uint32_t>(
        (sum_channel_duty * budget_.ma_per_channel_full + 127) / 255);
    const uint32_t idle_ma = static_cast<uint32_t>(count) * budget_.idle_ma_per_led;
    return dynamic_ma + idle_ma;
}

FrameTelemetry ColorPipeline::process_frame(
    const Rgb* pixels,
    size_t total_count,
    size_t ch_a_count,
    uint8_t* ch_a_wire,
    size_t ch_a_wire_cap,
    uint8_t* ch_b_wire,
    size_t ch_b_wire_cap) const {
    FrameTelemetry tel{};
    if (!pixels || total_count == 0) {
        tel.estimated_total_ma = budget_.mcu_overhead_ma;
        return tel;
    }

    const size_t clamped_total = std::min<size_t>(total_count, kMaxTotalLeds);
    const size_t count_a = std::min(ch_a_count, clamped_total);
    const size_t count_b = clamped_total - count_a;

    std::array<Rgbw, kMaxTotalLeds> staged{};
    const float br = static_cast<float>(brightness_) / 255.0f;

    for (size_t i = 0; i < clamped_total; ++i) {
        const Rgb scaled_in{
            static_cast<uint8_t>(std::lround(pixels[i].r * br)),
            static_cast<uint8_t>(std::lround(pixels[i].g * br)),
            static_cast<uint8_t>(std::lround(pixels[i].b * br)),
        };
        staged[i] = to_rgbw(apply_calibration(scaled_in));
    }

    const uint32_t raw_a = estimate_strip_ma(staged.data(), count_a);
    const uint32_t raw_b = estimate_strip_ma(staged.data() + count_a, count_b);
    const uint32_t idle_a = static_cast<uint32_t>(count_a) * budget_.idle_ma_per_led;
    const uint32_t idle_b = static_cast<uint32_t>(count_b) * budget_.idle_ma_per_led;
    const uint32_t dyn_a = raw_a > idle_a ? raw_a - idle_a : 0;
    const uint32_t dyn_b = raw_b > idle_b ? raw_b - idle_b : 0;

    // Enforce both per-channel harness ceiling and total SELV adapter ceiling uniformly
    float scale = 1.0f;
    if (dyn_a > 0 && raw_a > budget_.max_channel_ma) {
        const float avail = budget_.max_channel_ma > idle_a
            ? static_cast<float>(budget_.max_channel_ma - idle_a)
            : 0.0f;
        scale = std::min(scale, avail / static_cast<float>(dyn_a));
    }
    if (dyn_b > 0 && raw_b > budget_.max_channel_ma) {
        const float avail = budget_.max_channel_ma > idle_b
            ? static_cast<float>(budget_.max_channel_ma - idle_b)
            : 0.0f;
        scale = std::min(scale, avail / static_cast<float>(dyn_b));
    }

    const uint32_t total_fixed = budget_.mcu_overhead_ma + idle_a + idle_b;
    const uint32_t total_dyn = dyn_a + dyn_b;
    if (total_dyn > 0 && (total_fixed + total_dyn) > budget_.max_total_ma) {
        const float avail = budget_.max_total_ma > total_fixed
            ? static_cast<float>(budget_.max_total_ma - total_fixed)
            : 0.0f;
        scale = std::min(scale, avail / static_cast<float>(total_dyn));
    }

    scale = std::clamp(scale, 0.0f, 1.0f);
    if (scale < 0.999f) {
        tel.current_limited = true;
        tel.throttle_scale = scale;
        for (size_t i = 0; i < clamped_total; ++i) {
            staged[i].r = static_cast<uint8_t>(std::floor(staged[i].r * scale));
            staged[i].g = static_cast<uint8_t>(std::floor(staged[i].g * scale));
            staged[i].b = static_cast<uint8_t>(std::floor(staged[i].b * scale));
            staged[i].w = static_cast<uint8_t>(std::floor(staged[i].w * scale));
        }
    }

    tel.estimated_ch_a_ma = estimate_strip_ma(staged.data(), count_a);
    tel.estimated_ch_b_ma = estimate_strip_ma(staged.data() + count_a, count_b);
    tel.estimated_total_ma = tel.estimated_ch_a_ma + tel.estimated_ch_b_ma + budget_.mcu_overhead_ma;

    const size_t bpp = (strip_type_ == StripType::SK6812_GRBW) ? 4 : 3;
    const auto pack_channel = [bpp](const Rgbw* src, size_t n, uint8_t* dst, size_t cap) {
        if (!dst || cap < n * bpp) return;
        for (size_t i = 0; i < n; ++i) {
            const size_t off = i * bpp;
            dst[off + 0] = src[i].g;  // Wire order: G, R, B [, W]
            dst[off + 1] = src[i].r;
            dst[off + 2] = src[i].b;
            if (bpp == 4) {
                dst[off + 3] = src[i].w;
            }
        }
    };

    pack_channel(staged.data(), count_a, ch_a_wire, ch_a_wire_cap);
    pack_channel(staged.data() + count_a, count_b, ch_b_wire, ch_b_wire_cap);
    return tel;
}

}  // namespace biassync
