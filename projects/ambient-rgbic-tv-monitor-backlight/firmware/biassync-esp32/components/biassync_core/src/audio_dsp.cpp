#include "biassync/audio_dsp.hpp"

#include <algorithm>
#include <cmath>

namespace biassync {

AudioDsp::AudioDsp(uint32_t sample_rate_hz) {
    const float sr = std::max<float>(8000.0f, static_cast<float>(sample_rate_hz));
    const float dt = 1.0f / sr;
    const float rc_bass = 1.0f / (2.0f * 3.14159265f * 250.0f);
    const float rc_mid = 1.0f / (2.0f * 3.14159265f * 2500.0f);
    lp_alpha_ = dt / (rc_bass + dt);
    hp_alpha_ = dt / (rc_mid + dt);
}

void AudioDsp::reset() {
    lp_state_ = 0.0f;
    mid_lp_state_ = 0.0f;
    env_bass_ = 0.0f;
    env_mid_ = 0.0f;
    env_treble_ = 0.0f;
    avg_energy_ = 0.05f;
    agc_peak_ = 0.12f;
}

AudioBands AudioDsp::process_block(const int16_t* samples, size_t count) {
    AudioBands out{};
    if (!samples || count == 0) return out;

    float sum_b = 0.0f;
    float sum_m = 0.0f;
    float sum_t = 0.0f;
    float blk_peak = 0.0f;

    for (size_t i = 0; i < count; ++i) {
        const float x = static_cast<float>(samples[i]) / 32768.0f;
        lp_state_ += lp_alpha_ * (x - lp_state_);
        mid_lp_state_ += hp_alpha_ * (x - mid_lp_state_);

        const float bass_s = lp_state_;
        const float mid_s = mid_lp_state_ - lp_state_;
        const float treble_s = x - mid_lp_state_;

        sum_b += bass_s * bass_s;
        sum_m += mid_s * mid_s;
        sum_t += treble_s * treble_s;
        blk_peak = std::max(blk_peak, std::fabs(x));
    }

    const float inv_n = 1.0f / static_cast<float>(count);
    const float rms_b = std::sqrt(sum_b * inv_n);
    const float rms_m = std::sqrt(sum_m * inv_n);
    const float rms_t = std::sqrt(sum_t * inv_n);

    agc_peak_ = std::max(0.08f, std::max(blk_peak, agc_peak_ * 0.985f));
    const float norm_b = std::clamp((rms_b / agc_peak_) * 1.8f, 0.0f, 1.0f);
    const float norm_m = std::clamp((rms_m / agc_peak_) * 1.8f, 0.0f, 1.0f);
    const float norm_t = std::clamp((rms_t / agc_peak_) * 1.8f, 0.0f, 1.0f);

    env_bass_ = norm_b > env_bass_ ? norm_b : env_bass_ * 0.80f + norm_b * 0.20f;
    env_mid_ = norm_m > env_mid_ ? norm_m : env_mid_ * 0.80f + norm_m * 0.20f;
    env_treble_ = norm_t > env_treble_ ? norm_t : env_treble_ * 0.80f + norm_t * 0.20f;

    const float instant_energy = rms_b * 1.2f + rms_m * 0.4f;
    out.beat = instant_energy > (avg_energy_ * 1.45f) && instant_energy > 0.04f;
    avg_energy_ = avg_energy_ * 0.92f + instant_energy * 0.08f;

    out.bass = env_bass_;
    out.mid = env_mid_;
    out.treble = env_treble_;
    out.peak = std::clamp(blk_peak / agc_peak_, 0.0f, 1.0f);
    return out;
}

}  // namespace biassync
