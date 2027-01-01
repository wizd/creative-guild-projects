#include "ng_audio_dsp.h"

#include <math.h>
#include <string.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

static float goertzel_power(const int16_t *pcm, size_t n, float target_hz) {
    const float k = (float)n * target_hz / (float)NG_AUDIO_SAMPLE_RATE_HZ;
    const float omega = (2.0f * (float)M_PI * k) / (float)n;
    const float coeff = 2.0f * cosf(omega);
    float q0 = 0.0f;
    float q1 = 0.0f;
    float q2 = 0.0f;

    for (size_t i = 0; i < n; ++i) {
        /* Hann window reduces spectral leakage across adjacent bands */
        float w = 0.5f * (1.0f - cosf((2.0f * (float)M_PI * (float)i) / (float)(n - 1)));
        float x = ((float)pcm[i] / 32768.0f) * w;
        q0 = coeff * q1 - q2 + x;
        q2 = q1;
        q1 = q0;
    }
    float power = (q1 * q1 + q2 * q2 - q1 * q2 * coeff) / ((float)n * (float)n);
    return power > 0.0f ? power : 0.0f;
}

void ng_audio_detector_init(ng_audio_detector_t *det) {
    if (!det) {
        return;
    }
    memset(det, 0, sizeof(*det));
    det->frames_since_last_bark = 1000;
}

ng_audio_event_t ng_audio_detector_process(
    ng_audio_detector_t *det,
    const int16_t *pcm,
    size_t sample_count,
    ng_audio_metrics_t *out_metrics
) {
    ng_audio_metrics_t m;
    memset(&m, 0, sizeof(m));

    if (!det || !pcm || sample_count < 64) {
        if (out_metrics) {
            *out_metrics = m;
        }
        return NG_AUDIO_EVENT_NONE;
    }

    double sum_sq = 0.0;
    float peak = 0.0f;
    for (size_t i = 0; i < sample_count; ++i) {
        float x = (float)pcm[i] / 32768.0f;
        sum_sq += (double)x * (double)x;
        float ax = fabsf(x);
        if (ax > peak) {
            peak = ax;
        }
    }
    float rms = sqrtf((float)(sum_sq / (double)sample_count));
    m.rms_dbfs = (rms > 1e-6f) ? (20.0f * log10f(rms)) : -120.0f;
    m.crest_factor = (rms > 1e-6f) ? (peak / rms) : 1.0f;

    /* Multi-band Goertzel spectral probe */
    m.band_low_energy =
        goertzel_power(pcm, sample_count, 120.0f) +
        goertzel_power(pcm, sample_count, 210.0f);

    m.band_cry_fund =
        goertzel_power(pcm, sample_count, 420.0f) +
        goertzel_power(pcm, sample_count, 550.0f) +
        goertzel_power(pcm, sample_count, 720.0f);

    m.band_cry_harm =
        goertzel_power(pcm, sample_count, 1050.0f) +
        goertzel_power(pcm, sample_count, 1450.0f) +
        goertzel_power(pcm, sample_count, 2050.0f);

    m.band_high_hiss =
        goertzel_power(pcm, sample_count, 3600.0f) +
        goertzel_power(pcm, sample_count, 5000.0f);

    float total_probe = m.band_low_energy + m.band_cry_fund + m.band_cry_harm + m.band_high_hiss + 1e-12f;
    float cry_band = m.band_cry_fund + m.band_cry_harm;
    m.cry_spectral_ratio = cry_band / total_probe;

    if (det->cooldown_frames > 0) {
        det->cooldown_frames--;
    }
    if (det->frames_since_last_bark < 10000) {
        det->frames_since_last_bark++;
    }
    if (det->frames_since_last_bark > 50) { /* > 1.6s resets bark burst counter */
        det->bark_pulse_count = 0;
    }

    /* Broadband steady hiss/white-noise guard: high-frequency band comparable to mid band */
    bool is_broadband_hiss = (m.band_high_hiss > 0.22f * cry_band) && (m.crest_factor < 3.4f);

    /* Sharp impulsive bark frame: loud, high crest factor or sharp onset, mid-band dominant */
    bool is_bark_impulse =
        (m.rms_dbfs > -26.0f) &&
        (m.crest_factor >= 3.1f) &&
        (m.cry_spectral_ratio >= 0.45f);

    /* Sustained harmonic baby cry frame: vocal fundamental + harmonics, moderate crest factor */
    bool is_cry_frame =
        (m.rms_dbfs > -32.0f) &&
        (!is_broadband_hiss) &&
        (m.cry_spectral_ratio >= 0.58f) &&
        (m.band_cry_fund > 1e-6f) &&
        (m.crest_factor < 3.8f);

    if (is_bark_impulse && !det->prev_was_impulse) {
        det->bark_pulse_count++;
        det->frames_since_last_bark = 0;
    }
    det->prev_was_impulse = is_bark_impulse;

    if (is_cry_frame) {
        det->cry_streak_frames++;
    } else if (det->cry_streak_frames > 0) {
        det->cry_streak_frames--;
    }

    ng_audio_event_t ev = NG_AUDIO_EVENT_NONE;
    float conf = 0.0f;

    if (det->cooldown_frames == 0) {
        if (det->cry_streak_frames >= 12) { /* >= ~384ms sustained harmonic cry */
            ev = NG_AUDIO_EVENT_CRY;
            conf = fminf(0.99f, 0.70f + 0.28f * m.cry_spectral_ratio);
            det->cooldown_frames = 15;
        } else if (det->bark_pulse_count >= 2 && det->frames_since_last_bark <= 45) {
            ev = NG_AUDIO_EVENT_BARK;
            conf = fminf(0.96f, 0.68f + 0.08f * (float)det->bark_pulse_count);
            det->bark_pulse_count = 0;
            det->cooldown_frames = 15;
        } else if (m.rms_dbfs > -16.0f && !is_broadband_hiss && !is_cry_frame && !is_bark_impulse) {
            ev = NG_AUDIO_EVENT_NOISE;
            conf = 0.75f;
            det->cooldown_frames = 20;
        }
    }

    m.event = ev;
    m.confidence = conf;
    if (out_metrics) {
        *out_metrics = m;
    }
    return ev;
}

void ng_lullaby_synth_init(ng_lullaby_synth_t *synth, ng_lullaby_track_t track, float volume) {
    if (!synth) {
        return;
    }
    memset(synth, 0, sizeof(*synth));
    synth->track = track;
    synth->lcg_state = 0x5A17C0DEu;
    if (volume < 0.0f) {
        volume = 0.0f;
    } else if (volume > 1.0f) {
        volume = 1.0f;
    }
    synth->volume = volume;
}

static float next_white(ng_lullaby_synth_t *s) {
    s->lcg_state = s->lcg_state * 1664525u + 1013904223u;
    return ((float)((int32_t)(s->lcg_state >> 16) - 32768)) / 32768.0f;
}

void ng_lullaby_synth_fill(ng_lullaby_synth_t *synth, int16_t *out_pcm, size_t sample_count) {
    if (!synth || !out_pcm || sample_count == 0) {
        return;
    }
    if (synth->track == NG_TRACK_OFF || synth->volume <= 0.001f) {
        memset(out_pcm, 0, sample_count * sizeof(int16_t));
        return;
    }

    /* Nursery-safe SPL ceiling: cap max output amplitude at 0.55 full-scale */
    const float master_gain = synth->volume * 0.55f;

    /* Simple C-major lullaby melody (Hz): C4 C4 G4 G4 A4 A4 G4 - F4 F4 E4 E4 D4 D4 C4 - */
    static const float melody_hz[16] = {
        261.63f, 261.63f, 392.00f, 392.00f, 440.00f, 440.00f, 392.00f, 0.0f,
        349.23f, 349.23f, 329.63f, 329.63f, 293.66f, 293.66f, 261.63f, 0.0f
    };

    for (size_t i = 0; i < sample_count; ++i) {
        uint32_t idx = synth->sample_index++;
        float sample = 0.0f;

        if (synth->track == NG_TRACK_PINK_NOISE || synth->track == NG_TRACK_GENTLE_RAIN) {
            float w = next_white(synth);
            synth->pink_b0 = 0.997f * synth->pink_b0 + w * 0.029f;
            synth->pink_b1 = 0.985f * synth->pink_b1 + w * 0.032f;
            synth->pink_b2 = 0.950f * synth->pink_b2 + w * 0.048f;
            sample = (synth->pink_b0 + synth->pink_b1 + synth->pink_b2 + w * 0.08f) * 1.6f;
            if (synth->track == NG_TRACK_GENTLE_RAIN) {
                float slow_mod = 0.78f + 0.22f * sinf(2.0f * (float)M_PI * 0.18f * (float)idx / (float)NG_AUDIO_SAMPLE_RATE_HZ);
                sample *= slow_mod;
            }
        } else if (synth->track == NG_TRACK_LULLABY_TWINKLE) {
            uint32_t note_samples = NG_AUDIO_SAMPLE_RATE_HZ / 2; /* 0.5s per note */
            uint32_t note_idx = (idx / note_samples) % 16u;
            uint32_t pos = idx % note_samples;
            float f = melody_hz[note_idx];
            if (f > 1.0f) {
                float t = (float)pos / (float)NG_AUDIO_SAMPLE_RATE_HZ;
                float env = expf(-4.5f * t) * fminf(1.0f, t * 40.0f);
                sample = (0.75f * sinf(2.0f * (float)M_PI * f * t) +
                          0.20f * sinf(2.0f * (float)M_PI * 2.0f * f * t)) * env;
            }
        } else if (synth->track == NG_TRACK_HEARTBEAT) {
            /* 68 BPM soft womb-like lub-dub low-pass thump */
            uint32_t beat_len = (uint32_t)(NG_AUDIO_SAMPLE_RATE_HZ * 60 / 68);
            uint32_t pos = idx % beat_len;
            float t = (float)pos / (float)NG_AUDIO_SAMPLE_RATE_HZ;
            float lub = (t < 0.16f) ? sinf(2.0f * (float)M_PI * 58.0f * t) * expf(-18.0f * t) : 0.0f;
            float dub = (t > 0.24f && t < 0.40f)
                ? 0.7f * sinf(2.0f * (float)M_PI * 52.0f * (t - 0.24f)) * expf(-22.0f * (t - 0.24f))
                : 0.0f;
            sample = (lub + dub) * 0.9f;
        }

        sample *= master_gain;
        if (sample > 0.95f) sample = 0.95f;
        if (sample < -0.95f) sample = -0.95f;
        out_pcm[i] = (int16_t)(sample * 32767.0f);
    }
}
