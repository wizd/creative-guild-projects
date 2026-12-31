#pragma once

#include <cstdint>
#include "pipo/ahrs.hpp"

namespace pipo {

struct GestureConfig {
    float sample_hz{200.0f};
    float shake_full_scale_g{2.5f};   // Linear acceleration (g) corresponding to shake=1.0
    float shake_decay_per_sec{3.5f};  // Envelope decay rate
    float flick_threshold_g{1.6f};    // Instantaneous linear accel trigger for flick
    uint32_t flick_cooldown_ms{180};

    uint16_t fsr_tare_raw{60};        // Rest ADC baseline (12-bit 0..4095)
    uint16_t fsr_full_raw{3600};      // Full-press ADC reading
    float fsr_ema_alpha{0.25f};       // Smoothing factor
    float fsr_note_on_thresh{0.12f};  // Note-on threshold
    float fsr_note_off_thresh{0.06f}; // Hysteresis note-off threshold
};

struct GestureState {
    float linear_accel_g{0.0f};
    float shake_level{0.0f};      // [0, 1]
    bool flick_triggered{false};  // True on single sample when flick fires
    float fsr_pressure{0.0f};     // [0, 1]
    bool pad_active{false};
    bool pad_note_on{false};      // Edge trigger
    bool pad_note_off{false};     // Edge trigger
    uint8_t pad_velocity{0};      // [1, 127] when pad_note_on fires
};

class GestureEngine {
public:
    explicit GestureEngine(const GestureConfig& cfg = GestureConfig{});

    void reset();
    void setTareRaw(uint16_t tare) { cfg_.fsr_tare_raw = tare; }
    GestureState update(const Vec3& accel_g, const Quaternion& q, uint16_t fsr_raw, uint32_t now_ms);

private:
    GestureConfig cfg_;
    float shake_env_{0.0f};
    float fsr_smooth_{0.0f};
    bool pad_active_{false};
    uint32_t last_flick_ms_{0};
    bool has_flicked_{false};
};

}  // namespace pipo
