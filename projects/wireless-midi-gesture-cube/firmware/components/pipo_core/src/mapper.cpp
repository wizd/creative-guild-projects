#include "pipo/mapper.hpp"

#include <algorithm>
#include <cmath>

namespace pipo {

namespace {
float shapeUnipolar(float u, const AxisMappingConfig& cfg) {
    u = std::clamp(u, 0.0f, 1.0f);
    switch (cfg.shape) {
        case CurveShape::Linear:
            return u;
        case CurveShape::Exponential: {
            const float gamma = std::clamp(cfg.exponent, 0.15f, 8.0f);
            return std::pow(u, gamma);
        }
        case CurveShape::SCurve:
            // Cubic Hermite smoothstep (3u^2 - 2u^3)
            return u * u * (3.0f - 2.0f * u);
        case CurveShape::Stepped: {
            const float steps = static_cast<float>(std::max<uint8_t>(cfg.steps, 2));
            return std::floor(u * (steps - 1.0f) + 0.5f) / (steps - 1.0f);
        }
    }
    return u;
}
}  // namespace

float evaluateCurve(float raw_value, const AxisMappingConfig& cfg) {
    const float span = cfg.in_max - cfg.in_min;
    if (std::fabs(span) < 1e-6f) {
        return 0.0f;
    }
    const float dz = std::clamp(cfg.deadzone, 0.0f, 0.45f);
    float norm = std::clamp((raw_value - cfg.in_min) / span, 0.0f, 1.0f);

    float shaped = 0.0f;
    if (cfg.bipolar) {
        // Convert [0, 1] -> [-1, 1], apply symmetric center deadzone, shape magnitude, return to [0, 1]
        const float signed_v = norm * 2.0f - 1.0f;
        const float mag = std::fabs(signed_v);
        if (mag <= dz) {
            shaped = 0.5f;
        } else {
            const float active = (mag - dz) / (1.0f - dz);
            const float curved = shapeUnipolar(active, cfg);
            shaped = 0.5f + (signed_v >= 0.0f ? 0.5f : -0.5f) * curved;
        }
    } else {
        // Unipolar low-end deadzone
        if (norm <= dz) {
            shaped = 0.0f;
        } else {
            const float active = (norm - dz) / (1.0f - dz);
            shaped = shapeUnipolar(active, cfg);
        }
    }

    if (cfg.invert) {
        shaped = 1.0f - shaped;
    }
    return std::clamp(shaped, 0.0f, 1.0f);
}

AxisMapper::AxisMapper(const AxisMappingConfig& cfg) : cfg_(cfg) {}

void AxisMapper::setConfig(const AxisMappingConfig& cfg) {
    cfg_ = cfg;
    last_cc_ = -1;
}

void AxisMapper::reset() {
    last_cc_ = -1;
}

MappedOutput AxisMapper::process(float raw_value) {
    MappedOutput out{};
    if (!cfg_.enabled) {
        return out;
    }
    out.normalized = evaluateCurve(raw_value, cfg_);

    const float out_lo = static_cast<float>(std::min<uint8_t>(cfg_.out_min, 127));
    const float out_hi = static_cast<float>(std::min<uint8_t>(cfg_.out_max, 127));
    const int cc_int = static_cast<int>(std::lround(out_lo + out.normalized * (out_hi - out_lo)));
    const uint8_t cc_val = static_cast<uint8_t>(std::clamp(cc_int, 0, 127));
    out.midi_cc_val = cc_val;

    const int16_t hyst = static_cast<int16_t>(std::max<uint8_t>(cfg_.hysteresis, 1));
    if (last_cc_ < 0 || std::abs(static_cast<int>(cc_val) - static_cast<int>(last_cc_)) >= hyst ||
        ((cc_val == cfg_.out_min || cc_val == cfg_.out_max) && cc_val != last_cc_)) {
        last_cc_ = cc_val;
        out.midi_changed = true;
    }
    return out;
}

}  // namespace pipo
