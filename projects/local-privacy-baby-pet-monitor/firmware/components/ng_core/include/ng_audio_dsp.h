#ifndef NG_AUDIO_DSP_H
#define NG_AUDIO_DSP_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define NG_AUDIO_SAMPLE_RATE_HZ 16000
#define NG_AUDIO_FRAME_SAMPLES  512  /* 32 ms analysis window */

typedef enum {
    NG_AUDIO_EVENT_NONE = 0,
    NG_AUDIO_EVENT_CRY  = 1,
    NG_AUDIO_EVENT_BARK = 2,
    NG_AUDIO_EVENT_NOISE = 3
} ng_audio_event_t;

typedef enum {
    NG_TRACK_OFF = 0,
    NG_TRACK_PINK_NOISE = 1,
    NG_TRACK_GENTLE_RAIN = 2,
    NG_TRACK_LULLABY_TWINKLE = 3,
    NG_TRACK_HEARTBEAT = 4
} ng_lullaby_track_t;

typedef struct {
    float rms_dbfs;
    float crest_factor;
    float band_low_energy;     /* 80-250 Hz ambient/hum */
    float band_cry_fund;       /* 300-900 Hz cry fundamental */
    float band_cry_harm;       /* 900-2500 Hz cry harmonics */
    float band_high_hiss;      /* 3200-6000 Hz broadband hiss/white noise */
    float cry_spectral_ratio;
    ng_audio_event_t event;
    float confidence;
} ng_audio_metrics_t;

typedef struct {
    uint32_t cry_streak_frames;
    uint32_t bark_pulse_count;
    uint32_t frames_since_last_bark;
    uint32_t cooldown_frames;
    bool prev_was_impulse;
} ng_audio_detector_t;

typedef struct {
    ng_lullaby_track_t track;
    uint32_t sample_index;
    uint32_t lcg_state;
    float pink_b0;
    float pink_b1;
    float pink_b2;
    float volume; /* 0.0 to 1.0 (internally soft-limited for nursery safety) */
} ng_lullaby_synth_t;

void ng_audio_detector_init(ng_audio_detector_t *det);

/* Analyze one 512-sample 16kHz mono int16 PCM frame from INMP441 */
ng_audio_event_t ng_audio_detector_process(
    ng_audio_detector_t *det,
    const int16_t *pcm,
    size_t sample_count,
    ng_audio_metrics_t *out_metrics
);

void ng_lullaby_synth_init(ng_lullaby_synth_t *synth, ng_lullaby_track_t track, float volume);
void ng_lullaby_synth_fill(ng_lullaby_synth_t *synth, int16_t *out_pcm, size_t sample_count);

#ifdef __cplusplus
}
#endif

#endif /* NG_AUDIO_DSP_H */
