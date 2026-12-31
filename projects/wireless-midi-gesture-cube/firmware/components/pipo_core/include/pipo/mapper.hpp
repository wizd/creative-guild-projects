#pragma once

#include <cstdint>
#include <string>

namespace pipo {

enum class CurveShape : uint8_t {
    Linear = 0,
    Exponential = 1,
    SCurve = 2,
    Stepped = 3,
};

struct AxisMappingConfig {
    bool enabled{true};
    bool bipolar{true};        // true: maps [in_min, in_max] around center with center deadzone; false: [in_min, in_max] low-end deadzone
    float in_min{-90.0f};
    float in_max{90.0f};
    float deadzone{0.08f};     // [0.0, 0.45]
    CurveShape shape{CurveShape::Linear};
    float exponent{2.0f};      // Used for Exponential (gamma > 0.1)
    uint8_t steps{8};          // Used for Stepped (>= 2)
    bool invert{false};
    uint8_t midi_channel{0};   // 0..15 (MIDI Ch 1..16)
    uint8_t midi_cc{1};        // 0..127
    uint8_t out_min{0};        // 0..127
    uint8_t out_max{127};      // 0..127
    uint8_t hysteresis{1};     // Minimum CC delta to emit update
    std::string osc_address{"/pipo/axis"};
};

struct MappedOutput {
    float normalized{0.0f};    // [0.0, 1.0] post-curve output
    uint8_t midi_cc_val{0};    // [0, 127]
    bool midi_changed{false};
};

/// Pure stateless transfer function matching PipoStudio TypeScript curveMapper.ts
float evaluateCurve(float raw_value, const AxisMappingConfig& cfg);

class AxisMapper {
public:
    explicit AxisMapper(const AxisMappingConfig& cfg = AxisMappingConfig{});

    void setConfig(const AxisMappingConfig& cfg);
    const AxisMappingConfig& config() const { return cfg_; }
    void reset();

    MappedOutput process(float raw_value);

private:
    AxisMappingConfig cfg_;
    int16_t last_cc_{-1};
};

}  // namespace pipo
