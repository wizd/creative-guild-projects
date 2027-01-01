/*
 * QuadMic USB — Real-Time 48 kHz Vocal DSP Engine
 * MIT License — Copyright (c) 2026 Creative Guild Contributors
 */

#ifndef QUADMIC_DSP_H
#define QUADMIC_DSP_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define QUADMIC_DEFAULT_SAMPLE_RATE 48000U
#define QUADMIC_GAIN_MIN_DB         (-12.0f)
#define QUADMIC_GAIN_MAX_DB         (36.0f)
#define QUADMIC_GAIN_STEP_DB        (0.5f)
#define QUADMIC_MUTE_RAMP_MS        (15.0f)

typedef enum {
    QUADMIC_POLAR_CARDIOID = 0,
    QUADMIC_POLAR_OMNI     = 1,
} quadmic_polar_mode_t;

typedef struct {
    bool  enabled;
    float cutoff_hz;
    /* Double-precision biquad coefficients & DF2T state for 24-bit headroom */
    double b0, b1, b2, a1, a2;
    double z1, z2;
} quadmic_hpf_t;

typedef struct {
    bool  enabled;
    float threshold_db;
    float hysteresis_db;
    float range_db;
    float attack_coeff;
    float release_coeff;
    uint32_t hold_samples;
    uint32_t hold_counter;
    float env_lin;
    float gain_lin;
    bool  is_open;
} quadmic_gate_t;

typedef struct {
    bool  enabled;
    float threshold_db;
    float ratio;
    float knee_db;
    float makeup_db;
    float limiter_ceiling_db;
    float attack_coeff;
    float release_coeff;
    float limiter_rel_coeff;
    float env_db;
    float limiter_gain;
    float last_gr_db;
} quadmic_comp_t;

typedef struct {
    bool     muted;
    uint32_t ramp_samples;
    uint32_t ramp_pos;
    float    current_gain;
    bool     ramping;
} quadmic_mute_t;

typedef struct {
    float target_db;
    float current_lin;
    float target_lin;
    float smooth_coeff;
} quadmic_gain_t;

typedef struct {
    float    in_peak_dbfs;
    float    in_rms_dbfs;
    float    out_peak_dbfs;
    float    out_rms_dbfs;
    float    gain_reduction_db;
    uint32_t clipped_samples;
    bool     gate_open;
    bool     muted;
} quadmic_meter_t;

typedef struct {
    uint32_t             sample_rate;
    quadmic_polar_mode_t polar_mode;
    float                rear_prev_sample; /* 1-sample delay for 10mm V02 cardioid */
    quadmic_hpf_t        hpf;
    quadmic_gate_t       gate;
    quadmic_comp_t       comp;
    quadmic_mute_t       mute;
    quadmic_gain_t       gain;
    quadmic_meter_t      meter;
} quadmic_dsp_t;

/* Lifecycle & configuration */
void quadmic_dsp_init(quadmic_dsp_t *dsp, uint32_t sample_rate);
void quadmic_dsp_set_hpf(quadmic_dsp_t *dsp, bool enabled, float cutoff_hz);
void quadmic_dsp_set_gate(quadmic_dsp_t *dsp, bool enabled, float threshold_db);
void quadmic_dsp_set_comp(quadmic_dsp_t *dsp, bool enabled, float threshold_db, float ratio, float makeup_db);
void quadmic_dsp_set_polar(quadmic_dsp_t *dsp, quadmic_polar_mode_t mode);
void quadmic_dsp_set_mute(quadmic_dsp_t *dsp, bool muted);
void quadmic_dsp_set_gain_db(quadmic_dsp_t *dsp, float gain_db);
float quadmic_dsp_encoder_step(quadmic_dsp_t *dsp, int32_t detent_delta);

/* Real-time processing (zero dynamic allocation) */
void quadmic_dsp_process_mono(quadmic_dsp_t *dsp, const float *in, float *out, size_t frames);
void quadmic_dsp_process_dual_capsule(
    quadmic_dsp_t *dsp,
    const float *front_ch,
    const float *rear_ch,
    float *out_mono,
    size_t frames
);

/* 24-bit signed PCM conversion helpers (Q23 <-> float [-1, 1]) */
int32_t quadmic_float_to_pcm24(float sample);
float   quadmic_pcm24_to_float(int32_t pcm24);

#ifdef __cplusplus
}
#endif

#endif /* QUADMIC_DSP_H */
