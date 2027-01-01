#ifndef SOUNDCALM_DSP_H
#define SOUNDCALM_DSP_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define SOUNDCALM_SAMPLE_RATE 48000u
#define SOUNDCALM_NUM_SOUNDSCAPES 10u
#define SOUNDCALM_EQ_BANDS 5u

typedef enum {
    SC_SOUND_PURE_WHITE = 0,
    SC_SOUND_PAUL_KELLET_PINK = 1,
    SC_SOUND_BROWN_DEEP_OCEAN = 2,
    SC_SOUND_FAN_DESK_LOW = 3,
    SC_SOUND_FAN_BOX_MED = 4,
    SC_SOUND_FAN_INDUSTRIAL_HIGH = 5,
    SC_SOUND_FAN_TURBINE_WARM = 6,
    SC_SOUND_LIGHT_RAIN = 7,
    SC_SOUND_HEAVY_STORM = 8,
    SC_SOUND_FIREPLACE_HEARTH = 9
} soundcalm_soundscape_t;

typedef struct {
    float b0, b1, b2;
    float a1, a2;
    float z1, z2;
} sc_biquad_t;

typedef struct {
    soundcalm_soundscape_t soundscape;
    float volume;                       /* [0.0, 1.0] */
    float tone_cutoff_hz;               /* [800.0, 18000.0] */
    float eq_bands_db[SOUNDCALM_EQ_BANDS]; /* 60, 230, 910, 3600, 10000 Hz, [-12, +12] dB */
    uint32_t timer_total_seconds;       /* 0 = continuous, else e.g. 1800/3600/5400 */
    uint32_t fadeout_seconds;           /* default 900 (15 min) */
} soundcalm_config_t;

typedef struct {
    uint32_t rng_s[4];                  /* xoshiro128++ non-repeating state */
    uint32_t sample_rate;
    uint64_t sample_index;

    soundcalm_config_t cfg;

    /* Paul Kellet 7-pole pink noise state */
    float pk_b0, pk_b1, pk_b2, pk_b3, pk_b4, pk_b5, pk_b6;

    /* Brown / leaky integrator state */
    float brown_state;
    float brown_dc;

    /* Resonant formants for fans, rain, thunder, hearth */
    sc_biquad_t formant1;
    sc_biquad_t formant2;
    sc_biquad_t formant3;
    sc_biquad_t rain_bed_lp;
    sc_biquad_t rain_drop_bp;
    sc_biquad_t thunder_lp;
    sc_biquad_t crackle_hp;

    /* Stochastic acoustic event envelopes */
    float drop_env;
    float thunder_env;
    float crackle_env;
    float flutter_lp;
    float fan_mod_phase;
    float wave_phase_a;
    float wave_phase_b;

    /* Post-processing chain: 5-band EQ + gentle 2nd-order tone LPF */
    sc_biquad_t eq[SOUNDCALM_EQ_BANDS];
    sc_biquad_t tone_lp;

    /* Smoothed gain & fadeout */
    float smooth_gain;
    bool timer_finished;
} soundcalm_dsp_t;

const char *soundcalm_soundscape_key(soundcalm_soundscape_t id);
const char *soundcalm_soundscape_name(soundcalm_soundscape_t id);

void soundcalm_config_default(soundcalm_config_t *cfg);
void soundcalm_dsp_init(soundcalm_dsp_t *dsp, uint32_t sample_rate, uint32_t seed);
void soundcalm_dsp_apply_config(soundcalm_dsp_t *dsp, const soundcalm_config_t *cfg);

/* Reset fadeout timer clock without resetting PRNG state (keeps stream non-repeating) */
void soundcalm_dsp_reset_timer(soundcalm_dsp_t *dsp);

/* Compute current fadeout multiplier [0.0, 1.0] for sample_index */
float soundcalm_dsp_fade_gain(const soundcalm_dsp_t *dsp);

/* Render N mono floating-point samples in [-1.0, +1.0] */
void soundcalm_dsp_render_f32(soundcalm_dsp_t *dsp, float *out, size_t frames);

/* Render N mono 16-bit signed PCM samples with TPDF dither & soft limiter */
void soundcalm_dsp_render_i16(soundcalm_dsp_t *dsp, int16_t *out, size_t frames);

#ifdef __cplusplus
}
#endif

#endif /* SOUNDCALM_DSP_H */
