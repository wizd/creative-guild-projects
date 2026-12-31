#include "pipo/gesture.hpp"

#include <algorithm>
#include <cmath>

namespace pipo {

GestureEngine::GestureEngine(const GestureConfig& cfg) : cfg_(cfg) {}

void GestureEngine::reset() {
    shake_env_ = 0.0f;
    fsr_smooth_ = 0.0f;
    pad_active_ = false;
    last_flick_ms_ = 0;
    has_flicked_ = false;
}

GestureState GestureEngine::update(const Vec3& accel_g, const Quaternion& q, uint16_t fsr_raw, uint32_t now_ms) {
    GestureState st{};
    const float dt = 1.0f / std::max(cfg_.sample_hz, 1.0f);

    // Remove gravity vector estimated from AHRS quaternion
    const Vec3 g_est = q.expectedGravity();
    const float lx = accel_g.x - g_est.x;
    const float ly = accel_g.y - g_est.y;
    const float lz = accel_g.z - g_est.z;
    const float lin_mag = std::sqrt(lx * lx + ly * ly + lz * lz);
    st.linear_accel_g = lin_mag;

    // Leaky peak envelope for continuous shake modulation
    const float norm_shake = std::clamp(lin_mag / std::max(cfg_.shake_full_scale_g, 0.1f), 0.0f, 1.0f);
    const float decay = std::exp(-cfg_.shake_decay_per_sec * dt);
    shake_env_ = std::max(norm_shake, shake_env_ * decay);
    st.shake_level = shake_env_;

    // Discrete flick impulse detection with cooldown
    const bool cooldown_ok = !has_flicked_ || (now_ms - last_flick_ms_ >= cfg_.flick_cooldown_ms);
    if (lin_mag >= cfg_.flick_threshold_g && cooldown_ok) {
        st.flick_triggered = true;
        last_flick_ms_ = now_ms;
        has_flicked_ = true;
    }

    // FSR pressure conditioning
    const float denom = static_cast<float>(
        cfg_.fsr_full_raw > cfg_.fsr_tare_raw ? (cfg_.fsr_full_raw - cfg_.fsr_tare_raw) : 1
    );
    const float raw_norm = fsr_raw <= cfg_.fsr_tare_raw
        ? 0.0f
        : std::clamp(static_cast<float>(fsr_raw - cfg_.fsr_tare_raw) / denom, 0.0f, 1.0f);

    fsr_smooth_ += cfg_.fsr_ema_alpha * (raw_norm - fsr_smooth_);
    st.fsr_pressure = std::clamp(fsr_smooth_, 0.0f, 1.0f);

    // Hysteresis pad note-on / note-off
    if (!pad_active_ && st.fsr_pressure >= cfg_.fsr_note_on_thresh) {
        pad_active_ = true;
        st.pad_note_on = true;
        const float vel_norm = std::clamp((raw_norm - cfg_.fsr_note_on_thresh) / (1.0f - cfg_.fsr_note_on_thresh), 0.0f, 1.0f);
        st.pad_velocity = static_cast<uint8_t>(std::clamp(static_cast<int>(std::lround(28.0f + vel_norm * 99.0f)), 1, 127));
    } else if (pad_active_ && st.fsr_pressure <= cfg_.fsr_note_off_thresh) {
        pad_active_ = false;
        st.pad_note_off = true;
    }
    st.pad_active = pad_active_;
    return st;
}

}  // namespace pipo
