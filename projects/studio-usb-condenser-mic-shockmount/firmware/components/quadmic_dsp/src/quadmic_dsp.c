/*
 * QuadMic USB — Real-Time 48 kHz Vocal DSP Engine Implementation
 * Zero-allocation C11, shared between ESP32-S3 firmware and host verification tests.
 * MIT License — Copyright (c) 2026 Creative Guild Contributors
 */

#include "quadmic_dsp.h"

#include <math.h>
#include <string.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

static inline float clampf(float v, float lo, float hi) {
    if (v < lo) return lo;
    if (v > hi) return hi;
    return v;
}

static inline float db_to_lin(float db) {
    return powf(10.0f, db * 0.05f);
}

static inline float lin_to_db(float lin) {
    if (lin < 1e-6f) {
        return -120.0f;
    }
    return 20.0f * log10f(lin);
}

static void hpf_recompute(quadmic_hpf_t *hpf, uint32_t sample_rate) {
    const double fs = (double)(sample_rate > 0 ? sample_rate : QUADMIC_DEFAULT_SAMPLE_RATE);
    const double fc = (double)clampf(hpf->cutoff_hz, 20.0f, 300.0f);
    const double q  = 0.7071067811865476; /* 2nd-order Butterworth */

    const double w0    = 2.0 * M_PI * fc / fs;
    const double cosw0 = cos(w0);
    const double sinw0 = sin(w0);
    const double alpha = sinw0 / (2.0 * q);
    const double a0    = 1.0 + alpha;

    hpf->b0 =  ((1.0 + cosw0) * 0.5) / a0;
    hpf->b1 = -(1.0 + cosw0) / a0;
    hpf->b2 =  ((1.0 + cosw0) * 0.5) / a0;
    hpf->a1 = (-2.0 * cosw0) / a0;
    hpf->a2 =  (1.0 - alpha) / a0;
}

void quadmic_dsp_init(quadmic_dsp_t *dsp, uint32_t sample_rate) {
    if (!dsp) return;
    memset(dsp, 0, sizeof(*dsp));
    dsp->sample_rate = sample_rate > 0 ? sample_rate : QUADMIC_DEFAULT_SAMPLE_RATE;
    dsp->polar_mode  = QUADMIC_POLAR_CARDIOID;

    /* 80 Hz Butterworth HPF enabled by default */
    dsp->hpf.enabled   = true;
    dsp->hpf.cutoff_hz = 80.0f;
    hpf_recompute(&dsp->hpf, dsp->sample_rate);

    /* Smooth Noise Gate */
    dsp->gate.enabled       = true;
    dsp->gate.threshold_db  = -52.0f;
    dsp->gate.hysteresis_db = 4.0f;
    dsp->gate.range_db      = -48.0f;
    dsp->gate.attack_coeff  = expf(-1.0f / (0.002f * (float)dsp->sample_rate));
    dsp->gate.release_coeff = expf(-1.0f / (0.120f * (float)dsp->sample_rate));
    dsp->gate.hold_samples  = (uint32_t)(0.060f * (float)dsp->sample_rate);
    dsp->gate.gain_lin      = 1.0f;
    dsp->gate.is_open       = true;

    /* Soft-Knee Vocal Compressor + -1.0 dBFS Brickwall Limiter */
    dsp->comp.enabled            = true;
    dsp->comp.threshold_db       = -18.0f;
    dsp->comp.ratio              = 3.0f;
    dsp->comp.knee_db            = 6.0f;
    dsp->comp.makeup_db          = 4.0f;
    dsp->comp.limiter_ceiling_db = -1.0f;
    dsp->comp.attack_coeff       = expf(-1.0f / (0.005f * (float)dsp->sample_rate));
    dsp->comp.release_coeff      = expf(-1.0f / (0.080f * (float)dsp->sample_rate));
    dsp->comp.limiter_rel_coeff  = expf(-1.0f / (0.040f * (float)dsp->sample_rate));
    dsp->comp.env_db             = -120.0f;
    dsp->comp.limiter_gain       = 1.0f;

    /* Clickless 15 ms Raised-Cosine Tap-to-Mute */
    dsp->mute.muted        = false;
    dsp->mute.ramp_samples = (uint32_t)((QUADMIC_MUTE_RAMP_MS * 0.001f) * (float)dsp->sample_rate);
    if (dsp->mute.ramp_samples < 32U) dsp->mute.ramp_samples = 32U;
    dsp->mute.current_gain = 1.0f;
    dsp->mute.ramping      = false;

    /* Gain Knob Synchronizer (0 dB default) */
    dsp->gain.target_db    = 0.0f;
    dsp->gain.current_lin  = 1.0f;
    dsp->gain.target_lin   = 1.0f;
    dsp->gain.smooth_coeff = expf(-1.0f / (0.010f * (float)dsp->sample_rate));

    dsp->meter.in_peak_dbfs  = -120.0f;
    dsp->meter.in_rms_dbfs   = -120.0f;
    dsp->meter.out_peak_dbfs = -120.0f;
    dsp->meter.out_rms_dbfs  = -120.0f;
}

void quadmic_dsp_set_hpf(quadmic_dsp_t *dsp, bool enabled, float cutoff_hz) {
    if (!dsp) return;
    dsp->hpf.enabled = enabled;
    if (fabsf(cutoff_hz - dsp->hpf.cutoff_hz) > 0.1f) {
        dsp->hpf.cutoff_hz = clampf(cutoff_hz, 20.0f, 300.0f);
        hpf_recompute(&dsp->hpf, dsp->sample_rate);
    }
}

void quadmic_dsp_set_gate(quadmic_dsp_t *dsp, bool enabled, float threshold_db) {
    if (!dsp) return;
    dsp->gate.enabled      = enabled;
    dsp->gate.threshold_db = clampf(threshold_db, -80.0f, -15.0f);
}

void quadmic_dsp_set_comp(quadmic_dsp_t *dsp, bool enabled, float threshold_db, float ratio, float makeup_db) {
    if (!dsp) return;
    dsp->comp.enabled      = enabled;
    dsp->comp.threshold_db = clampf(threshold_db, -40.0f, -2.0f);
    dsp->comp.ratio        = clampf(ratio, 1.0f, 12.0f);
    dsp->comp.makeup_db    = clampf(makeup_db, 0.0f, 18.0f);
}

void quadmic_dsp_set_polar(quadmic_dsp_t *dsp, quadmic_polar_mode_t mode) {
    if (!dsp) return;
    dsp->polar_mode = mode;
}

void quadmic_dsp_set_mute(quadmic_dsp_t *dsp, bool muted) {
    if (!dsp) return;
    if (dsp->mute.muted == muted) return;
    dsp->mute.muted = muted;
    dsp->mute.ramping = true;
    /* Preserve continuity if reversed mid-ramp */
    float progress = muted ? (1.0f - dsp->mute.current_gain) : dsp->mute.current_gain;
    progress = clampf(progress, 0.0f, 1.0f);
    dsp->mute.ramp_pos = (uint32_t)(progress * (float)dsp->mute.ramp_samples);
}

void quadmic_dsp_set_gain_db(quadmic_dsp_t *dsp, float gain_db) {
    if (!dsp) return;
    dsp->gain.target_db  = clampf(gain_db, QUADMIC_GAIN_MIN_DB, QUADMIC_GAIN_MAX_DB);
    dsp->gain.target_lin = db_to_lin(dsp->gain.target_db);
}

float quadmic_dsp_encoder_step(quadmic_dsp_t *dsp, int32_t detent_delta) {
    if (!dsp) return 0.0f;
    float next_db = dsp->gain.target_db + (float)detent_delta * QUADMIC_GAIN_STEP_DB;
    quadmic_dsp_set_gain_db(dsp, next_db);
    return dsp->gain.target_db;
}

static inline float process_hpf_sample(quadmic_hpf_t *hpf, float x) {
    if (!hpf->enabled) return x;
    double xd = (double)x;
    double yd = hpf->b0 * xd + hpf->z1;
    hpf->z1   = hpf->b1 * xd - hpf->a1 * yd + hpf->z2;
    hpf->z2   = hpf->b2 * xd - hpf->a2 * yd;
    return (float)yd;
}

static inline float process_gate_sample(quadmic_gate_t *g, float x) {
    if (!g->enabled) {
        g->is_open = true;
        return x;
    }
    float ax = fabsf(x);
    if (ax > g->env_lin) {
        g->env_lin = g->attack_coeff * g->env_lin + (1.0f - g->attack_coeff) * ax;
    } else {
        g->env_lin = g->release_coeff * g->env_lin + (1.0f - g->release_coeff) * ax;
    }
    float env_db = lin_to_db(g->env_lin);
    if (g->is_open) {
        if (env_db < (g->threshold_db - g->hysteresis_db)) {
            if (g->hold_counter > 0U) {
                g->hold_counter--;
            } else {
                g->is_open = false;
            }
        } else {
            g->hold_counter = g->hold_samples;
        }
    } else {
        if (env_db >= g->threshold_db) {
            g->is_open = true;
            g->hold_counter = g->hold_samples;
        }
    }
    float target = g->is_open ? 1.0f : db_to_lin(g->range_db);
    float coeff  = g->is_open ? g->attack_coeff : g->release_coeff;
    g->gain_lin  = coeff * g->gain_lin + (1.0f - coeff) * target;
    return x * g->gain_lin;
}

static inline float process_comp_sample(quadmic_comp_t *c, float x) {
    float y = x;
    if (c->enabled) {
        float level_db = lin_to_db(fabsf(x));
        if (level_db > c->env_db) {
            c->env_db = c->attack_coeff * c->env_db + (1.0f - c->attack_coeff) * level_db;
        } else {
            c->env_db = c->release_coeff * c->env_db + (1.0f - c->release_coeff) * level_db;
        }

        /* Soft-knee gain computer */
        float overshoot = c->env_db - c->threshold_db;
        float half_knee = 0.5f * c->knee_db;
        float gr_db = 0.0f;
        if (overshoot <= -half_knee) {
            gr_db = 0.0f;
        } else if (overshoot >= half_knee) {
            gr_db = overshoot * (1.0f - 1.0f / c->ratio);
        } else {
            float k = overshoot + half_knee;
            gr_db = (1.0f - 1.0f / c->ratio) * (k * k) / (2.0f * c->knee_db);
        }

        c->last_gr_db = gr_db;
        float total_gain_db = c->makeup_db - gr_db;
        y = x * db_to_lin(total_gain_db);
    } else {
        c->last_gr_db = 0.0f;
    }

    /* Brickwall Peak Limiter (-1.0 dBFS ceiling): guarantees 0 clipped samples */
    const float ceiling = db_to_lin(c->limiter_ceiling_db);
    float abs_y = fabsf(y);
    float needed_gain = (abs_y > ceiling) ? (ceiling / abs_y) : 1.0f;
    if (needed_gain < c->limiter_gain) {
        c->limiter_gain = needed_gain; /* Instantaneous attack */
    } else {
        c->limiter_gain = c->limiter_rel_coeff * c->limiter_gain + (1.0f - c->limiter_rel_coeff) * needed_gain;
    }
    y *= c->limiter_gain;
    if (c->enabled) {
        float lim_gr = -lin_to_db(c->limiter_gain);
        if (lim_gr > 0.0f) {
            c->last_gr_db += lim_gr;
        }
    }
    return clampf(y, -ceiling, ceiling);
}

static inline float process_mute_sample(quadmic_mute_t *m, float x) {
    if (m->ramping) {
        m->ramp_pos++;
        if (m->ramp_pos >= m->ramp_samples) {
            m->ramping      = false;
            m->current_gain = m->muted ? 0.0f : 1.0f;
        } else {
            /* Raised-cosine (Hann) half-curve: zero slope at start & end -> zero click */
            float t = (float)m->ramp_pos / (float)m->ramp_samples;
            float hann = 0.5f * (1.0f - cosf((float)M_PI * t));
            m->current_gain = m->muted ? (1.0f - hann) : hann;
        }
    } else {
        m->current_gain = m->muted ? 0.0f : 1.0f;
    }
    return x * m->current_gain;
}

void quadmic_dsp_process_mono(quadmic_dsp_t *dsp, const float *in, float *out, size_t frames) {
    if (!dsp || !in || !out || frames == 0U) return;

    float in_peak = 0.0f;
    float out_peak = 0.0f;
    double in_sq = 0.0;
    double out_sq = 0.0;
    float max_gr = 0.0f;
    uint32_t clips = 0U;

    for (size_t i = 0; i < frames; i++) {
        /* 1. Smooth input gain knob */
        dsp->gain.current_lin = dsp->gain.smooth_coeff * dsp->gain.current_lin
                              + (1.0f - dsp->gain.smooth_coeff) * dsp->gain.target_lin;
        float x = in[i] * dsp->gain.current_lin;

        float ax = fabsf(x);
        if (ax > in_peak) in_peak = ax;
        in_sq += (double)x * (double)x;

        /* 2. 80 Hz Butterworth High-Pass Filter */
        float y = process_hpf_sample(&dsp->hpf, x);

        /* 3. Smooth Noise Gate */
        y = process_gate_sample(&dsp->gate, y);

        /* 4. Soft-Knee Vocal Compressor + Brickwall -1.0 dBFS Limiter */
        y = process_comp_sample(&dsp->comp, y);
        if (dsp->comp.last_gr_db > max_gr) max_gr = dsp->comp.last_gr_db;

        /* 5. Clickless 15 ms Raised-Cosine Tap-to-Mute */
        y = process_mute_sample(&dsp->mute, y);

        float ay = fabsf(y);
        if (ay > out_peak) out_peak = ay;
        if (ay >= 0.9999f) clips++;
        out_sq += (double)y * (double)y;

        out[i] = y;
    }

    dsp->meter.in_peak_dbfs      = lin_to_db(in_peak);
    dsp->meter.in_rms_dbfs       = lin_to_db((float)sqrt(in_sq / (double)frames));
    dsp->meter.out_peak_dbfs     = lin_to_db(out_peak);
    dsp->meter.out_rms_dbfs      = lin_to_db((float)sqrt(out_sq / (double)frames));
    dsp->meter.gain_reduction_db = max_gr;
    dsp->meter.clipped_samples  += clips;
    dsp->meter.gate_open         = dsp->gate.is_open;
    dsp->meter.muted             = dsp->mute.muted;
}

void quadmic_dsp_process_dual_capsule(
    quadmic_dsp_t *dsp,
    const float *front_ch,
    const float *rear_ch,
    float *out_mono,
    size_t frames
) {
    if (!dsp || !front_ch || !rear_ch || !out_mono || frames == 0U) return;

    /* Combine dual capsules into out_mono in-place, then run mono vocal chain */
    for (size_t i = 0; i < frames; i++) {
        float f = front_ch[i];
        float r = rear_ch[i];
        float combined;
        if (dsp->polar_mode == QUADMIC_POLAR_OMNI) {
            combined = 0.5f * (f + r);
        } else {
            /* First-order differential cardioid beamformer for 10mm V02 MEMS array:
             * Delay rear capsule by 1 sample (~20.8 us @ 48kHz) and subtract with gain normalization. */
            float r_delayed = dsp->rear_prev_sample;
            combined = 0.72f * f - 0.52f * r_delayed;
        }
        dsp->rear_prev_sample = r;
        out_mono[i] = combined;
    }

    quadmic_dsp_process_mono(dsp, out_mono, out_mono, frames);
}

int32_t quadmic_float_to_pcm24(float sample) {
    float s = clampf(sample, -1.0f, 0.99999988f);
    double scaled = (double)s * 8388607.0;
    if (scaled > 8388607.0) scaled = 8388607.0;
    if (scaled < -8388608.0) scaled = -8388608.0;
    return (int32_t)llround(scaled);
}

float quadmic_pcm24_to_float(int32_t pcm24) {
    if (pcm24 > 8388607) pcm24 = 8388607;
    if (pcm24 < -8388608) pcm24 = -8388608;
    return (float)((double)pcm24 / 8388608.0);
}
