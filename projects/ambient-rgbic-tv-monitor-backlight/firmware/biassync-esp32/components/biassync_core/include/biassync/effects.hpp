#pragma once

#include "biassync/types.hpp"
#include <cstddef>
#include <cstdint>

namespace biassync {

struct EffectParams {
    BuiltinMode mode = BuiltinMode::Bias6500K;
    uint8_t speed = 128;      // 0..255
    uint8_t intensity = 160;  // 0..255
    Rgb primary{0, 210, 255};
    Rgb secondary{255, 64, 180};
    Rgb tertiary{255, 190, 40};
};

class EffectEngine {
public:
    static const char* mode_name(BuiltinMode mode);

    static void render(
        const EffectParams& params,
        uint32_t time_ms,
        const AudioBands& audio,
        Rgb* out_pixels,
        size_t count);

    static Rgb hsv_to_rgb(float h_deg, float s, float v);
    static Rgb lerp_rgb(Rgb a, Rgb b, float t);
};

}  // namespace biassync
