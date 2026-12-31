#include "audio_dsp.h"

#include <math.h>
#include <stddef.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

static inline int16_t clamp_i16(int32_t v)
{
    if (v > 32767) {
        return 32767;
    }
    if (v < -32768) {
        return -32768;
    }
    return (int16_t)v;
}

void audio_dc_blocker_init(audio_dc_blocker_t *st)
{
    if (!st) {
        return;
    }
    st->prev_x = 0;
    st->prev_y = 0;
}

void audio_inmp441_to_pcm16(audio_dc_blocker_t *dc,
                            const int32_t *in_samples,
                            int16_t *out_pcm16,
                            size_t count,
                            uint16_t gain_q8)
{
    if (!in_samples || !out_pcm16 || count == 0) {
        return;
    }
    for (size_t i = 0; i < count; ++i) {
        /* INMP441 delivers signed 24-bit left-justified in 32-bit slot; >> 14 retains headroom */
        int32_t x = in_samples[i] >> 14;
        int32_t y = x;
        if (dc) {
            /* High-pass DC blocker: y[n] = x[n] - x[n-1] + 0.992 * y[n-1] (254/256) */
            y = x - dc->prev_x + ((dc->prev_y * 254) >> 8);
            dc->prev_x = x;
            dc->prev_y = y;
        }
        int64_t scaled = ((int64_t)y * (int64_t)gain_q8) >> 8;
        if (scaled > 32767) {
            scaled = 32767;
        } else if (scaled < -32768) {
            scaled = -32768;
        }
        out_pcm16[i] = (int16_t)scaled;
    }
}

void audio_apply_volume_pcm16(const int16_t *in_pcm,
                              int16_t *out_pcm,
                              size_t count,
                              uint8_t volume_pct)
{
    if (!in_pcm || !out_pcm || count == 0) {
        return;
    }
    uint32_t v = volume_pct > 100U ? 100U : volume_pct;
    for (size_t i = 0; i < count; ++i) {
        int32_t scaled = ((int32_t)in_pcm[i] * (int32_t)v) / 100;
        out_pcm[i] = clamp_i16(scaled);
    }
}

uint16_t audio_compute_rms_pcm16(const int16_t *pcm, size_t count)
{
    if (!pcm || count == 0) {
        return 0;
    }
    uint64_t sum_sq = 0;
    for (size_t i = 0; i < count; ++i) {
        int32_t s = (int32_t)pcm[i];
        sum_sq += (uint64_t)(s * s);
    }
    double mean = (double)sum_sq / (double)count;
    double rms  = sqrt(mean);
    if (rms > 32767.0) {
        rms = 32767.0;
    }
    return (uint16_t)(rms + 0.5);
}

void audio_chime_init(audio_chime_gen_t *gen, uint32_t sample_rate_hz, uint8_t volume_pct)
{
    if (!gen) {
        return;
    }
    gen->sample_index   = 0;
    gen->sample_rate_hz = sample_rate_hz > 0 ? sample_rate_hz : AUDIO_SAMPLE_RATE_HZ;
    gen->total_samples  = (gen->sample_rate_hz * 1050U) / 1000U; /* 1.05s chime */
    gen->volume_pct     = volume_pct > 100U ? 100U : volume_pct;
}

size_t audio_chime_render(audio_chime_gen_t *gen, int16_t *out_pcm, size_t count)
{
    if (!gen || !out_pcm || count == 0 || gen->sample_index >= gen->total_samples) {
        return 0;
    }
    const double sr        = (double)gen->sample_rate_hz;
    const double split_s   = 0.38; /* Ding -> Dong transition */
    const double amp_scale = ((double)gen->volume_pct / 100.0) * 22000.0;

    size_t written = 0;
    while (written < count && gen->sample_index < gen->total_samples) {
        double t = (double)gen->sample_index / sr;
        double sample = 0.0;

        /* Note 1: E5 (659.25 Hz) + soft 2nd harmonic */
        if (t >= 0.0) {
            double env1 = exp(-5.8 * t);
            double attack1 = (t < 0.006) ? (t / 0.006) : 1.0;
            sample += attack1 * env1 * (0.78 * sin(2.0 * M_PI * 659.25 * t) +
                                        0.22 * sin(2.0 * M_PI * 1318.50 * t));
        }
        /* Note 2: C5 (523.25 Hz) + soft 2nd harmonic starting at 380 ms */
        if (t >= split_s) {
            double t2 = t - split_s;
            double env2 = exp(-4.2 * t2);
            double attack2 = (t2 < 0.008) ? (t2 / 0.008) : 1.0;
            sample += attack2 * env2 * (0.80 * sin(2.0 * M_PI * 523.25 * t2) +
                                        0.20 * sin(2.0 * M_PI * 1046.50 * t2));
        }

        out_pcm[written++] = clamp_i16((int32_t)(sample * amp_scale));
        gen->sample_index++;
    }
    return written;
}
