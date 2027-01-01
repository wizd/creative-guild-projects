#include "goertzel_1050hz.h"

#include <math.h>
#include <string.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

static float goertzel_coeff(float target_hz, float sample_rate_hz) {
    return 2.0f * cosf((float)(2.0 * M_PI * ((double)target_hz / (double)sample_rate_hz)));
}

static float goertzel_power(const int16_t *pcm, size_t count, float coeff) {
    float s0 = 0.0f;
    float s1 = 0.0f;
    float s2 = 0.0f;
    for (size_t i = 0; i < count; ++i) {
        float x = (float)pcm[i] / 32768.0f;
        /* Hann window suppresses spectral leakage from adjacent voice/tones */
        float w = 0.5f * (1.0f - cosf((float)(2.0 * M_PI * (double)i / (double)(count - 1U))));
        s0 = (x * w) + coeff * s1 - s2;
        s2 = s1;
        s1 = s0;
    }
    float power = s1 * s1 + s2 * s2 - coeff * s1 * s2;
    return (power > 0.0f) ? power : 0.0f;
}

void sa_goertzel_init(sa_goertzel_1050_t *det, uint8_t confirm_frames, sa_alert_wake_cb_t wake_cb, void *wake_ctx) {
    if (!det) return;
    memset(det, 0, sizeof(*det));
    det->coeff_target = goertzel_coeff(SA_ALERT_TARGET_HZ, (float)SA_ALERT_SAMPLE_RATE_HZ);
    det->coeff_guard_lo = goertzel_coeff(SA_ALERT_GUARD_LO_HZ, (float)SA_ALERT_SAMPLE_RATE_HZ);
    det->coeff_guard_hi = goertzel_coeff(SA_ALERT_GUARD_HI_HZ, (float)SA_ALERT_SAMPLE_RATE_HZ);
    det->min_rms = 0.03f;
    det->min_purity = 0.35f;
    det->min_sideband_ratio = 6.0f;
    det->confirm_frames = (confirm_frames == 0U) ? 4U : confirm_frames;
    det->wake_cb = wake_cb;
    det->wake_ctx = wake_ctx;
}

bool sa_goertzel_process_block(sa_goertzel_1050_t *det, const int16_t *pcm, size_t count) {
    if (!det || !pcm || count < 32U) {
        return false;
    }

    /* Compute windowed signal energy for purity normalization */
    float sum_sq = 0.0f;
    float win_energy = 0.0f;
    for (size_t i = 0; i < count; ++i) {
        float x = (float)pcm[i] / 32768.0f;
        sum_sq += x * x;
        float w = 0.5f * (1.0f - cosf((float)(2.0 * M_PI * (double)i / (double)(count - 1U))));
        float wx = x * w;
        win_energy += wx * wx;
    }
    float rms = sqrtf(sum_sq / (float)count);
    float p_target = goertzel_power(pcm, count, det->coeff_target);
    float p_lo = goertzel_power(pcm, count, det->coeff_guard_lo);
    float p_hi = goertzel_power(pcm, count, det->coeff_guard_hi);

    /* Parseval-scaled single-tone energy ratio (0..1 for pure sinusoid) */
    float denom = win_energy * (float)count * 0.5f;
    float purity = (denom > 1e-9f) ? (p_target / denom) : 0.0f;
    float max_guard = (p_lo > p_hi) ? p_lo : p_hi;
    float sideband_ratio = p_target / (max_guard + 1e-7f);

    det->last_target_power = p_target;
    det->last_purity = purity;
    det->last_sideband_ratio = sideband_ratio;

    bool frame_hit = (rms >= det->min_rms) &&
                     (purity >= det->min_purity) &&
                     (sideband_ratio >= det->min_sideband_ratio);

    if (frame_hit) {
        if (det->consecutive_hits < 255U) {
            det->consecutive_hits++;
        }
        if (det->consecutive_hits >= det->confirm_frames) {
            bool newly_woken = !det->speaker_wake_latched;
            det->alert_active = true;
            det->speaker_wake_latched = true;
            if (newly_woken && det->wake_cb) {
                det->wake_cb(det->wake_ctx, purity, sideband_ratio);
            }
        }
    } else {
        if (det->consecutive_hits > 0U) {
            det->consecutive_hits--;
        }
        if (det->consecutive_hits == 0U) {
            det->alert_active = false;
        }
    }
    return det->alert_active;
}

void sa_goertzel_acknowledge_alert(sa_goertzel_1050_t *det) {
    if (!det) return;
    det->alert_active = false;
    det->speaker_wake_latched = false;
    det->consecutive_hits = 0U;
}
