#ifndef POCKETSYNTH_DSP_ENGINE_H
#define POCKETSYNTH_DSP_ENGINE_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define PS_SAMPLE_RATE      44100
#define PS_NUM_TRACKS       4
#define PS_LEAD_VOICES      4
#define PS_CHORD_VOICES     4
#define PS_DRUM_VOICES      6

typedef enum {
    PS_TRACK_DRUM    = 0,
    PS_TRACK_FM_BASS = 1,
    PS_TRACK_LEAD    = 2,
    PS_TRACK_CHORD   = 3,
} ps_track_id_t;

typedef enum {
    PS_WAVE_SAW      = 0,
    PS_WAVE_SQUARE   = 1,
    PS_WAVE_TRI      = 2,
    PS_WAVE_FM       = 3,
} ps_waveform_t;

typedef enum {
    PS_CHORD_MAJ7    = 0,
    PS_CHORD_MIN7    = 1,
    PS_CHORD_DOM7    = 2,
    PS_CHORD_SUS4    = 3,
    PS_CHORD_MIN9    = 4,
    PS_CHORD_POWER5  = 5,
} ps_chord_type_t;

typedef struct {
    uint8_t waveform;   /* ps_waveform_t (0..3) */
    uint8_t level;      /* 0..127 */
    uint8_t pan;        /* 0..127 (64 = center) */
    uint8_t cutoff;     /* 0..127 */
    uint8_t reso;       /* 0..127 */
    uint8_t attack;     /* 0..127 */
    uint8_t decay;      /* 0..127 */
    uint8_t sustain;    /* 0..127 */
    uint8_t release;    /* 0..127 */
    uint8_t extra;      /* FM index / detune / stereo spread (0..127) */
    bool    muted;
} ps_track_patch_t;

typedef struct {
    float low;
    float band;
} ps_svf_t;

typedef struct {
    int   stage;        /* 0=idle, 1=attack, 2=decay, 3=sustain, 4=release */
    float level;
    float attack_inc;
    float decay_dec;
    float sustain_lvl;
    float release_dec;
} ps_adsr_t;

typedef struct {
    bool      active;
    uint8_t   drum_note;
    float     phase;
    float     phase2;
    float     env;
    float     pitch_env;
    float     velocity;
    uint32_t  age_samples;
    ps_svf_t  filter;
} ps_drum_voice_t;

typedef struct {
    bool      active;
    uint8_t   note;
    float     carrier_phase;
    float     mod_phase;
    float     freq;
    float     velocity;
    float     mod_env;
    uint32_t  gate_remaining;
    ps_adsr_t adsr;
    ps_svf_t  filter;
} ps_fm_voice_t;

typedef struct {
    bool      active;
    uint8_t   note;
    float     phase;
    float     phase2;
    float     freq;
    float     velocity;
    float     pan_l;
    float     pan_r;
    uint32_t  gate_remaining;
    uint32_t  age;
    ps_adsr_t adsr;
    ps_svf_t  filter;
} ps_poly_voice_t;

typedef struct {
    uint32_t         sample_rate;
    uint32_t         rng_state;
    uint32_t         voice_clock;
    float            master_cutoff;   /* 0.0 .. 1.0 macro (RV1) */
    float            master_reso;     /* 0.0 .. 1.0 macro (RV2) */
    float            master_volume;   /* 0.0 .. 1.0 */
    float            dc_x_l, dc_y_l;
    float            dc_x_r, dc_y_r;
    ps_track_patch_t patches[PS_NUM_TRACKS];
    ps_drum_voice_t  drums[PS_DRUM_VOICES];
    ps_fm_voice_t    fm_bass;
    ps_poly_voice_t  lead[PS_LEAD_VOICES];
    ps_poly_voice_t  chord[PS_CHORD_VOICES];
    float            scope_buf[128];
    uint8_t          scope_pos;
} ps_dsp_t;

void  ps_dsp_init(ps_dsp_t *dsp, uint32_t sample_rate);
void  ps_dsp_set_default_patches(ps_dsp_t *dsp);
void  ps_dsp_set_macros(ps_dsp_t *dsp, float cutoff_norm, float reso_norm);
float ps_midi_note_to_hz(uint8_t note);

void  ps_dsp_trigger_drum(ps_dsp_t *dsp, uint8_t note, uint8_t velocity);
void  ps_dsp_trigger_fm_bass(ps_dsp_t *dsp, uint8_t note, uint8_t velocity, uint32_t gate_samples);
void  ps_dsp_trigger_lead(ps_dsp_t *dsp, uint8_t note, uint8_t velocity, uint32_t gate_samples);
void  ps_dsp_trigger_chord(ps_dsp_t *dsp, uint8_t root_note, uint8_t chord_type, uint8_t velocity, uint32_t gate_samples);

/* Render `num_frames` stereo frames into interleaved int16_t buffer [L0, R0, L1, R1, ...] */
void  ps_dsp_render_i16(ps_dsp_t *dsp, int16_t *out_interleaved, uint32_t num_frames);
void  ps_dsp_render_f32(ps_dsp_t *dsp, float *out_left, float *out_right, uint32_t num_frames);

#ifdef __cplusplus
}
#endif

#endif /* POCKETSYNTH_DSP_ENGINE_H */
