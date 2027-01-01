#pragma once

#include "biassync/types.hpp"
#include <cstddef>
#include <cstdint>

namespace biassync {

// Lightweight real-time 3-band audio envelope & beat detector for INMP441 I2S 16kHz mono PCM.
// Uses cascaded one-pole IIR splitters (low <250Hz, mid 250..2500Hz, treble >2500Hz)
// with fast-attack / slow-decay AGC for zero-allocation embedded execution.
class AudioDsp {
public:
    explicit AudioDsp(uint32_t sample_rate_hz = 16000);

    void reset();
    AudioBands process_block(const int16_t* samples, size_t count);

private:
    float lp_alpha_ = 0.09f;
    float hp_alpha_ = 0.55f;
    float lp_state_ = 0.0f;
    float mid_lp_state_ = 0.0f;
    float env_bass_ = 0.0f;
    float env_mid_ = 0.0f;
    float env_treble_ = 0.0f;
    float avg_energy_ = 0.05f;
    float agc_peak_ = 0.12f;
};

}  // namespace biassync
