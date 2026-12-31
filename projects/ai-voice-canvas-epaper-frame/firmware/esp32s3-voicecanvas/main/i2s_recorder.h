#ifndef VOICECANVAS_I2S_RECORDER_H
#define VOICECANVAS_I2S_RECORDER_H

#include <stddef.h>
#include <stdint.h>
#include "esp_err.h"

/**
 * Record 16 kHz, 16-bit mono WAV audio from the INMP441 I2S digital MEMS microphone
 * into PSRAM while the Push-To-Talk button (GPIO5) is held, up to max_seconds.
 * Caller owns the returned heap/PSRAM buffer (*out_wav_buf) and must free() it.
 */
esp_err_t i2s_record_ptt_wav(uint32_t max_seconds, uint8_t **out_wav_buf, size_t *out_wav_len);

#endif /* VOICECANVAS_I2S_RECORDER_H */
