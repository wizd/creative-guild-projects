#include "soundcalm_dsp.h"

#include <math.h>
#include <string.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

static const char *const kSoundscapeKeys[SOUNDCALM_NUM_SOUNDSCAPES] = {
    "pure_white",
    "paul_kellet_pink",
    "brown_deep_ocean",
    "fan_desk_low",
    "fan_box_med",
    "fan_industrial_high",
    "fan_turbine_warm",
    "light_rain",
    "heavy_storm",
    "fireplace_hearth"
};

static const char *const kSoundscapeNames[SOUNDCALM_NUM_SOUNDSCAPES] = {
    "Pure White Noise",
    "Paul Kellet Pink Noise",
    "Brown / Deep Ocean",
    "Desk Fan (Low)",
    "Classic Box Fan (Med)",
    "Air Circulator Fan (High)",
    "Warm Turbine Fan",
    "Light Steady Rain",
    "Heavy Rainstorm & Distant Thunder",
    "Fireplace Hearth"
};

static const float kEqFreqs[SOUNDCALM_EQ_BANDS] = {
    60.0f, 230.0f, 910.0f, 3600.0f, 10000.0f
};

static inline float clampf(float x, float lo, float hi) {
    if (x < lo) return lo;
    if (x > hi) return hi;
    return x;
}

/* --- xoshiro128++ PRNG (period 2^128 - 1, truly non-looping) --- */
static inline uint32_t rotl32(const uint32_t x, int k) {
    return (x << k) | (x >> (32 - k));
}

static uint32_t splitmix32(uint32_t *state) {
    uint32_t z = (*state += 0x9E3779B9u);
    z = (z ^ (z >> 16)) * 0x85EBCA6Bu;
    z = (z ^ (z >> 13)) * 0xC2B2AE35u;
    return z ^ (z >> 16);
}

static inline uint32_t rng_next_u32(soundcalm_dsp_t *dsp) {
    uint32_t *s = dsp->rng_s;
    const uint32_t result = rotl32(s[0] + s[3], 7) + s[0];
    const uint32_t t = s[1] << 9;
    s[2] ^= s[0];
    s[3] ^= s[1];
    s[1] ^= s[2];
    s[0] ^= s[3];
    s[2] ^= t;
    s[3] = rotl32(s[3], 11);
    return result;
}

/* Uniform float in [-1.0, +1.0] */
static inline float rng_uniform_bipolar(soundcalm_dsp_t *dsp) {
    uint32_t u = rng_next_u32(dsp) >> 8; /* 24 bits */
    return ((float)u * (1.0f / 8388608.0f)) - 1.0f;
}

/* Uniform float in [0.0, 1.0) */
static inline float rng_uniform_01(soundcalm_dsp_t *dsp) {
    uint32_t u = rng_next_u32(dsp) >> 8;
    return (float)u * (1.0f / 16777216.0f);
}

/* --- Biquad Filter Helpers (Direct Form II Transposed) --- */
static void biquad_reset(sc_biquad_t *q) {
    q->z1 = 0.0f;
    q->z2 = 0.0f;
}

static void biquad_set_bypass(sc_biquad_t *q) {
    q->b0 = 1.0f; q->b1 = 0.0f; q->b2 = 0.0f;
    q->a1 = 0.0f; q->a2 = 0.0f;
}

static void biquad_set_lowpass(sc_biquad_t *q, float sr, float fc, float Q) {
    fc = clampf(fc, 20.0f, sr * 0.45f);
    float w0 = 2.0f * (float)M_PI * fc / sr;
    float cw = cosf(w0);
    float sw = sinf(w0);
    float alpha = sw / (2.0f * Q);
    float a0 = 1.0f + alpha;
    q->b0 = ((1.0f - cw) * 0.5f) / a0;
    q->b1 = (1.0f - cw) / a0;
    q->b2 = ((1.0f - cw) * 0.5f) / a0;
    q->a1 = (-2.0f * cw) / a0;
    q->a2 = (1.0f - alpha) / a0;
}

static void biquad_set_highpass(sc_biquad_t *q, float sr, float fc, float Q) {
    fc = clampf(fc, 20.0f, sr * 0.45f);
    float w0 = 2.0f * (float)M_PI * fc / sr;
    float cw = cosf(w0);
    float sw = sinf(w0);
    float alpha = sw / (2.0f * Q);
    float a0 = 1.0f + alpha;
    q->b0 = ((1.0f + cw) * 0.5f) / a0;
    q->b1 = (-(1.0f + cw)) / a0;
    q->b2 = ((1.0f + cw) * 0.5f) / a0;
    q->a1 = (-2.0f * cw) / a0;
    q->a2 = (1.0f - alpha) / a0;
}

static void biquad_set_bandpass(sc_biquad_t *q, float sr, float fc, float Q) {
    fc = clampf(fc, 20.0f, sr * 0.45f);
    float w0 = 2.0f * (float)M_PI * fc / sr;
    float cw = cosf(w0);
    float sw = sinf(w0);
    float alpha = sw / (2.0f * Q);
    float a0 = 1.0f + alpha;
    q->b0 = alpha / a0;
    q->b1 = 0.0f;
    q->b2 = -alpha / a0;
    q->a1 = (-2.0f * cw) / a0;
    q->a2 = (1.0f - alpha) / a0;
}

static void biquad_set_peaking(sc_biquad_t *q, float sr, float fc, float Q, float gain_db) {
    if (fabsf(gain_db) < 0.05f) {
        biquad_set_bypass(q);
        return;
    }
    fc = clampf(fc, 20.0f, sr * 0.45f);
    float A = powf(10.0f, gain_db / 40.0f);
    float w0 = 2.0f * (float)M_PI * fc / sr;
    float cw = cosf(w0);
    float sw = sinf(w0);
    float alpha = sw / (2.0f * Q);
    float a0 = 1.0f + alpha / A;
    q->b0 = (1.0f + alpha * A) / a0;
    q->b1 = (-2.0f * cw) / a0;
    q->b2 = (1.0f - alpha * A) / a0;
    q->a1 = (-2.0f * cw) / a0;
    q->a2 = (1.0f - alpha / A) / a0;
}

static inline float biquad_process(sc_biquad_t *q, float x) {
    float y = q->b0 * x + q->z1;
    q->z1 = q->b1 * x - q->a1 * y + q->z2;
    q->z2 = q->b2 * x - q->a2 * y;
    return y;
}

/* Paul Kellet 7-pole pink noise filter (-3 dB/oct from ~20Hz to ~20kHz) */
static inline float next_paul_kellet_pink(soundcalm_dsp_t *dsp, float white) {
    dsp->pk_b0 = 0.99886f * dsp->pk_b0 + white * 0.0555179f;
    dsp->pk_b1 = 0.99332f * dsp->pk_b1 + white * 0.0750759f;
    dsp->pk_b2 = 0.96900f * dsp->pk_b2 + white * 0.1538520f;
    dsp->pk_b3 = 0.86650f * dsp->pk_b3 + white * 0.3104856f;
    dsp->pk_b4 = 0.55000f * dsp->pk_b4 + white * 0.5329522f;
    dsp->pk_b5 = -0.7616f * dsp->pk_b5 - white * 0.0168980f;
    float pink = dsp->pk_b0 + dsp->pk_b1 + dsp->pk_b2 + dsp->pk_b3 + dsp->pk_b4 + dsp->pk_b5 + dsp->pk_b6 + white * 0.5362f;
    dsp->pk_b6 = white * 0.115926f;
    return pink * 0.11f;
}

/* Leaky-integrated Brownian noise (-6 dB/oct) with DC blocker */
static inline float next_brown(soundcalm_dsp_t *dsp, float white) {
    dsp->brown_state = 0.9965f * dsp->brown_state + white * 0.045f;
    /* High-pass DC stabilization around 12 Hz */
    dsp->brown_dc = 0.9984f * dsp->brown_dc + 0.0016f * dsp->brown_state;
    return (dsp->brown_state - dsp->brown_dc) * 1.45f;
}

const char *soundcalm_soundscape_key(soundcalm_soundscape_t id) {
    if ((unsigned)id >= SOUNDCALM_NUM_SOUNDSCAPES) return "unknown";
    return kSoundscapeKeys[(unsigned)id];
}

const char *soundcalm_soundscape_name(soundcalm_soundscape_t id) {
    if ((unsigned)id >= SOUNDCALM_NUM_SOUNDSCAPES) return "Unknown";
    return kSoundscapeNames[(unsigned)id];
}

void soundcalm_config_default(soundcalm_config_t *cfg) {
    memset(cfg, 0, sizeof(*cfg));
    cfg->soundscape = SC_SOUND_PAUL_KELLET_PINK;
    cfg->volume = 0.65f;
    cfg->tone_cutoff_hz = 12000.0f;
    cfg->timer_total_seconds = 0u;
    cfg->fadeout_seconds = 900u; /* 15 minutes */
}

static void configure_soundscape_filters(soundcalm_dsp_t *dsp) {
    float sr = (float)dsp->sample_rate;
    switch (dsp->cfg.soundscape) {
        case SC_SOUND_FAN_DESK_LOW:
            biquad_set_bandpass(&dsp->formant1, sr, 110.0f, 3.2f);
            biquad_set_bandpass(&dsp->formant2, sr, 220.0f, 3.5f);
            biquad_set_lowpass(&dsp->formant3, sr, 1600.0f, 0.707f);
            break;
        case SC_SOUND_FAN_BOX_MED:
            biquad_set_bandpass(&dsp->formant1, sr, 145.0f, 2.8f);
            biquad_set_bandpass(&dsp->formant2, sr, 290.0f, 3.0f);
            biquad_set_bandpass(&dsp->formant3, sr, 580.0f, 2.4f);
            break;
        case SC_SOUND_FAN_INDUSTRIAL_HIGH:
            biquad_set_bandpass(&dsp->formant1, sr, 195.0f, 2.6f);
            biquad_set_bandpass(&dsp->formant2, sr, 410.0f, 2.8f);
            biquad_set_bandpass(&dsp->formant3, sr, 820.0f, 2.2f);
            break;
        case SC_SOUND_FAN_TURBINE_WARM:
            biquad_set_bandpass(&dsp->formant1, sr, 125.0f, 2.4f);
            biquad_set_bandpass(&dsp->formant2, sr, 310.0f, 3.2f);
            biquad_set_lowpass(&dsp->formant3, sr, 950.0f, 0.707f);
            break;
        case SC_SOUND_LIGHT_RAIN:
            biquad_set_lowpass(&dsp->rain_bed_lp, sr, 4800.0f, 0.707f);
            biquad_set_bandpass(&dsp->rain_drop_bp, sr, 3400.0f, 2.5f);
            break;
        case SC_SOUND_HEAVY_STORM:
            biquad_set_lowpass(&dsp->rain_bed_lp, sr, 6200.0f, 0.707f);
            biquad_set_bandpass(&dsp->rain_drop_bp, sr, 2400.0f, 1.8f);
            biquad_set_lowpass(&dsp->thunder_lp, sr, 110.0f, 0.85f);
            break;
        case SC_SOUND_FIREPLACE_HEARTH:
            /* Warm hearth ember bed (band-shaped 50..320Hz, prevents sub-20Hz speaker excursion) */
            biquad_set_bandpass(&dsp->formant1, sr, 150.0f, 0.70f);
            biquad_set_highpass(&dsp->crackle_hp, sr, 2600.0f, 0.9f);
            biquad_set_bandpass(&dsp->formant2, sr, 1400.0f, 1.5f);
            break;
        default:
            biquad_set_bypass(&dsp->formant1);
            biquad_set_bypass(&dsp->formant2);
            biquad_set_bypass(&dsp->formant3);
            break;
    }
}

void soundcalm_dsp_init(soundcalm_dsp_t *dsp, uint32_t sample_rate, uint32_t seed) {
    memset(dsp, 0, sizeof(*dsp));
    dsp->sample_rate = sample_rate > 0u ? sample_rate : SOUNDCALM_SAMPLE_RATE;
    uint32_t sm = seed ? seed : 0x5C41CA1Du;
    for (int i = 0; i < 4; ++i) {
        dsp->rng_s[i] = splitmix32(&sm);
    }
    soundcalm_config_default(&dsp->cfg);
    soundcalm_dsp_apply_config(dsp, &dsp->cfg);
    dsp->smooth_gain = 0.0f;
}

void soundcalm_dsp_apply_config(soundcalm_dsp_t *dsp, const soundcalm_config_t *cfg) {
    soundcalm_soundscape_t prev_mode = dsp->cfg.soundscape;
    dsp->cfg = *cfg;
    if ((unsigned)dsp->cfg.soundscape >= SOUNDCALM_NUM_SOUNDSCAPES) {
        dsp->cfg.soundscape = SC_SOUND_PAUL_KELLET_PINK;
    }
    dsp->cfg.volume = clampf(dsp->cfg.volume, 0.0f, 1.0f);
    dsp->cfg.tone_cutoff_hz = clampf(dsp->cfg.tone_cutoff_hz, 800.0f, 18000.0f);
    if (dsp->cfg.fadeout_seconds == 0u) {
        dsp->cfg.fadeout_seconds = 900u;
    }

    float sr = (float)dsp->sample_rate;
    for (size_t i = 0; i < SOUNDCALM_EQ_BANDS; ++i) {
        dsp->cfg.eq_bands_db[i] = clampf(dsp->cfg.eq_bands_db[i], -12.0f, 12.0f);
        biquad_set_peaking(&dsp->eq[i], sr, kEqFreqs[i], 1.1f, dsp->cfg.eq_bands_db[i]);
    }

    if (dsp->cfg.tone_cutoff_hz >= 17500.0f) {
        biquad_set_bypass(&dsp->tone_lp);
    } else {
        biquad_set_lowpass(&dsp->tone_lp, sr, dsp->cfg.tone_cutoff_hz, 0.7071f);
    }

    if (prev_mode != dsp->cfg.soundscape || dsp->sample_index == 0u) {
        biquad_reset(&dsp->formant1);
        biquad_reset(&dsp->formant2);
        biquad_reset(&dsp->formant3);
        biquad_reset(&dsp->rain_bed_lp);
        biquad_reset(&dsp->rain_drop_bp);
        biquad_reset(&dsp->thunder_lp);
        biquad_reset(&dsp->crackle_hp);
        configure_soundscape_filters(dsp);
    }
}

void soundcalm_dsp_reset_timer(soundcalm_dsp_t *dsp) {
    dsp->sample_index = 0u;
    dsp->timer_finished = false;
}

float soundcalm_dsp_fade_gain(const soundcalm_dsp_t *dsp) {
    if (dsp->cfg.timer_total_seconds == 0u) {
        return 1.0f;
    }
    double t_sec = (double)dsp->sample_index / (double)dsp->sample_rate;
    double total = (double)dsp->cfg.timer_total_seconds;
    if (t_sec >= total) {
        return 0.0f;
    }
    double fade_dur = (double)dsp->cfg.fadeout_seconds;
    if (fade_dur > total) {
        fade_dur = total;
    }
    double fade_start = total - fade_dur;
    if (t_sec <= fade_start) {
        return 1.0f;
    }
    double u = (t_sec - fade_start) / fade_dur; /* [0, 1] */
    return (float)(0.5 * (1.0 + cos(M_PI * u)));
}

static inline float soft_limit(float x) {
    /* Transparent linear up to 0.70, smooth tanh saturation ceiling below 0.96 */
    if (fabsf(x) <= 0.70f) {
        return x;
    }
    float sign = x >= 0.0f ? 1.0f : -1.0f;
    float excess = fabsf(x) - 0.70f;
    return sign * (0.70f + 0.26f * tanhf(excess / 0.26f));
}

static float synthesize_one_sample(soundcalm_dsp_t *dsp) {
    float sr = (float)dsp->sample_rate;
    float w = rng_uniform_bipolar(dsp);
    float sample = 0.0f;

    switch (dsp->cfg.soundscape) {
        case SC_SOUND_PURE_WHITE: {
            /* Sum two uniform samples for soft TPDF-like white noise with flat spectrum */
            float w2 = rng_uniform_bipolar(dsp);
            sample = (w + w2) * 0.22f;
            break;
        }
        case SC_SOUND_PAUL_KELLET_PINK: {
            sample = next_paul_kellet_pink(dsp, w) * 1.15f;
            break;
        }
        case SC_SOUND_BROWN_DEEP_OCEAN: {
            float br = next_brown(dsp, w);
            /* Irrational dual-LFO swell (0.11 Hz and 0.0679 Hz) for organic ocean breathing */
            dsp->wave_phase_a += 2.0f * (float)M_PI * 0.11f / sr;
            dsp->wave_phase_b += 2.0f * (float)M_PI * 0.0679f / sr;
            if (dsp->wave_phase_a > 2.0f * (float)M_PI) dsp->wave_phase_a -= 2.0f * (float)M_PI;
            if (dsp->wave_phase_b > 2.0f * (float)M_PI) dsp->wave_phase_b -= 2.0f * (float)M_PI;
            float swell = 0.88f + 0.07f * sinf(dsp->wave_phase_a) + 0.05f * sinf(dsp->wave_phase_b);
            sample = br * swell * 0.95f;
            break;
        }
        case SC_SOUND_FAN_DESK_LOW: {
            float pink = next_paul_kellet_pink(dsp, w);
            float f1 = biquad_process(&dsp->formant1, w) * 0.55f;
            float f2 = biquad_process(&dsp->formant2, w) * 0.35f;
            float body = biquad_process(&dsp->formant3, pink);
            dsp->fan_mod_phase += 2.0f * (float)M_PI * 0.43f / sr;
            if (dsp->fan_mod_phase > 2.0f * (float)M_PI) dsp->fan_mod_phase -= 2.0f * (float)M_PI;
            float air = 0.96f + 0.04f * sinf(dsp->fan_mod_phase);
            sample = (body * 0.90f + f1 + f2) * air;
            break;
        }
        case SC_SOUND_FAN_BOX_MED: {
            float pink = next_paul_kellet_pink(dsp, w);
            float f1 = biquad_process(&dsp->formant1, w) * 0.60f;
            float f2 = biquad_process(&dsp->formant2, w) * 0.42f;
            float f3 = biquad_process(&dsp->formant3, w) * 0.28f;
            sample = pink * 0.85f + f1 + f2 + f3;
            break;
        }
        case SC_SOUND_FAN_INDUSTRIAL_HIGH: {
            float pink = next_paul_kellet_pink(dsp, w);
            float f1 = biquad_process(&dsp->formant1, w) * 0.58f;
            float f2 = biquad_process(&dsp->formant2, w) * 0.45f;
            float f3 = biquad_process(&dsp->formant3, w) * 0.35f;
            sample = (pink * 0.78f + w * 0.08f + f1 + f2 + f3) * 0.95f;
            break;
        }
        case SC_SOUND_FAN_TURBINE_WARM: {
            float br = next_brown(dsp, w);
            float pink = next_paul_kellet_pink(dsp, w);
            float f1 = biquad_process(&dsp->formant1, w) * 0.50f;
            float f2 = biquad_process(&dsp->formant2, w) * 0.28f;
            float body = biquad_process(&dsp->formant3, pink);
            sample = (br * 0.45f + body * 0.70f + f1 + f2) * 0.92f;
            break;
        }
        case SC_SOUND_LIGHT_RAIN: {
            float pink = next_paul_kellet_pink(dsp, w);
            float bed = biquad_process(&dsp->rain_bed_lp, pink);
            /* Stochastic Poisson droplet triggers (~38 drops/sec) */
            if (rng_uniform_01(dsp) < (38.0f / sr)) {
                dsp->drop_env += 0.30f + 0.45f * rng_uniform_01(dsp);
                if (dsp->drop_env > 1.2f) dsp->drop_env = 1.2f;
            }
            dsp->drop_env *= 0.992f;
            float drops = biquad_process(&dsp->rain_drop_bp, w * dsp->drop_env) * 0.85f;
            sample = (bed * 0.92f + drops * 0.35f);
            break;
        }
        case SC_SOUND_HEAVY_STORM: {
            float pink = next_paul_kellet_pink(dsp, w);
            float br = next_brown(dsp, w);
            float bed = biquad_process(&dsp->rain_bed_lp, pink * 0.95f + w * 0.06f);
            if (rng_uniform_01(dsp) < (95.0f / sr)) {
                dsp->drop_env += 0.25f + 0.40f * rng_uniform_01(dsp);
                if (dsp->drop_env > 1.4f) dsp->drop_env = 1.4f;
            }
            dsp->drop_env *= 0.994f;
            /* Occasional distant low-frequency rolling thunder (~0.25 events/sec) */
            if (rng_uniform_01(dsp) < (0.25f / sr)) {
                dsp->thunder_env = 0.70f + 0.30f * rng_uniform_01(dsp);
            }
            dsp->thunder_env *= 0.99993f;
            float thunder = biquad_process(&dsp->thunder_lp, br) * dsp->thunder_env * 1.15f;
            float drops = biquad_process(&dsp->rain_drop_bp, w * dsp->drop_env) * 0.45f;
            sample = (bed * 0.82f + drops + thunder) * 0.88f;
            break;
        }
        case SC_SOUND_FIREPLACE_HEARTH: {
            float br = next_brown(dsp, w);
            float bed = biquad_process(&dsp->formant1, br) * 1.15f;
            /* Organic low-frequency flame flutter */
            dsp->flutter_lp = 0.9992f * dsp->flutter_lp + 0.0008f * rng_uniform_bipolar(dsp);
            float flame_mod = 0.85f + 2.4f * dsp->flutter_lp;
            flame_mod = clampf(flame_mod, 0.55f, 1.25f);
            /* Stochastic wood crackle impulses (~14 crackles/sec, fast decay) */
            if (rng_uniform_01(dsp) < (14.0f / sr)) {
                dsp->crackle_env = 0.35f + 0.65f * rng_uniform_01(dsp);
            }
            dsp->crackle_env *= 0.975f;
            float crack = biquad_process(&dsp->crackle_hp, w * dsp->crackle_env) * 0.60f;
            float warm_mid = biquad_process(&dsp->formant2, next_paul_kellet_pink(dsp, w)) * 0.22f;
            sample = (bed * flame_mod + warm_mid + crack) * 0.85f;
            break;
        }
        default:
            sample = w * 0.2f;
            break;
    }

    /* 5-Band Parametric EQ */
    for (size_t i = 0; i < SOUNDCALM_EQ_BANDS; ++i) {
        sample = biquad_process(&dsp->eq[i], sample);
    }

    /* Gentle Low-Pass Tone Control */
    sample = biquad_process(&dsp->tone_lp, sample);

    /* Smooth Volume + 15-min Fadeout Envelope (prevents clicks on startup/changes) */
    float fade = soundcalm_dsp_fade_gain(dsp);
    float target_gain = dsp->cfg.volume * fade;
    /* ~12 ms one-pole gain smoother eliminates startup/parameter pops */
    dsp->smooth_gain += (target_gain - dsp->smooth_gain) * 0.002f;
    sample *= dsp->smooth_gain;

    dsp->sample_index++;
    if (dsp->cfg.timer_total_seconds > 0u &&
        dsp->sample_index >= (uint64_t)dsp->cfg.timer_total_seconds * (uint64_t)dsp->sample_rate) {
        dsp->timer_finished = true;
    }
    return soft_limit(sample);
}

void soundcalm_dsp_render_f32(soundcalm_dsp_t *dsp, float *out, size_t frames) {
    for (size_t i = 0; i < frames; ++i) {
        out[i] = synthesize_one_sample(dsp);
    }
}

void soundcalm_dsp_render_i16(soundcalm_dsp_t *dsp, int16_t *out, size_t frames) {
    for (size_t i = 0; i < frames; ++i) {
        float s = synthesize_one_sample(dsp);
        /* TPDF dither at +/- 1 LSB */
        float dither = (rng_uniform_01(dsp) - rng_uniform_01(dsp)) * (1.0f / 32768.0f);
        float scaled = clampf(s + dither, -0.9999f, 0.9999f) * 32767.0f;
        out[i] = (int16_t)lrintf(scaled);
    }
}
