#ifndef AUDIO_DSP_H
#define AUDIO_DSP_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define AUDIO_SAMPLE_RATE_HZ 16000U
#define AUDIO_FRAME_MS       20U
#define AUDIO_FRAME_SAMPLES  ((AUDIO_SAMPLE_RATE_HZ * AUDIO_FRAME_MS) / 1000U) /* 320 samples */
#define AUDIO_FRAME_BYTES    (AUDIO_FRAME_SAMPLES * sizeof(int16_t))           /* 640 bytes */

typedef struct {
    int32_t prev_x;
    int32_t prev_y;
} audio_dc_blocker_t;

void audio_dc_blocker_init(audio_dc_blocker_t *st);

/**
 * Convert INMP441 I2S 32-bit left-aligned 24-bit signed samples to 16-bit PCM.
 * Applies DC removal + configurable digital gain (Q8 fixed point, 256 = 1.0x) + saturation.
 */
void audio_inmp441_to_pcm16(audio_dc_blocker_t *dc,
                            const int32_t *in_samples,
                            int16_t *out_pcm16,
                            size_t count,
                            uint16_t gain_q8);

/**
 * Scale speaker PCM16 samples by volume percentage (0..100) with hard saturation.
 * Protects the 15x8x4mm 1W micro-speaker from distortion/clipping.
 */
void audio_apply_volume_pcm16(const int16_t *in_pcm,
                              int16_t *out_pcm,
                              size_t count,
                              uint8_t volume_pct);

/** Compute RMS amplitude (0..32767) for simple voice activity / VU meter telemetry. */
uint16_t audio_compute_rms_pcm16(const int16_t *pcm, size_t count);

typedef struct {
    uint32_t sample_index;
    uint32_t total_samples;
    uint32_t sample_rate_hz;
    uint8_t  volume_pct;
} audio_chime_gen_t;

/**
 * Initialize a pleasant two-tone "Ding-Dong" doorbell chime generator:
 *   Note 1 (Ding): E5 (659.25 Hz) + 2nd harmonic, 0..380 ms with exponential decay
 *   Note 2 (Dong): C5 (523.25 Hz) + 2nd harmonic, 380..1050 ms with exponential decay
 */
void audio_chime_init(audio_chime_gen_t *gen, uint32_t sample_rate_hz, uint8_t volume_pct);

/** Fill up to `count` PCM16 samples. Returns samples written (0 when chime finished). */
size_t audio_chime_render(audio_chime_gen_t *gen, int16_t *out_pcm, size_t count);

#ifdef __cplusplus
}
#endif

#endif /* AUDIO_DSP_H */
