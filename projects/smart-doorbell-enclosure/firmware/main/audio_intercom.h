#ifndef AUDIO_INTERCOM_H
#define AUDIO_INTERCOM_H

#include "esp_err.h"
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/** Callback invoked when a 20ms (640B) PCM16 microphone frame is captured for WS uplink. */
typedef void (*audio_mic_frame_cb_t)(const int16_t *pcm, size_t samples, uint16_t rms, void *ctx);

/** Initialize ESP-IDF 5.x full-duplex I2S0 channel (INMP441 RX + MAX98357A TX, 16kHz). */
esp_err_t audio_intercom_init(void);

/** Register callback for captured mic frames during active intercom. */
void audio_intercom_set_mic_cb(audio_mic_frame_cb_t cb, void *ctx);

/** Set speaker volume (0..100%). */
void audio_intercom_set_volume(uint8_t volume_pct);
uint8_t audio_intercom_get_volume(void);

/** Play built-in two-tone Ding-Dong chime asynchronously through MAX98357A. */
esp_err_t audio_intercom_play_chime(void);

/** Enable/disable bidirectional intercom session (powers up I2S + AMP_SD_MODE). */
esp_err_t audio_intercom_set_session(bool active, bool ptt_speaking);

/** Feed downlink PCM16 audio frame received from WebSocket /ws/audio into MAX98357A TX. */
esp_err_t audio_intercom_feed_speaker(const int16_t *pcm, size_t samples);

bool audio_intercom_is_active(void);

#ifdef __cplusplus
}
#endif

#endif /* AUDIO_INTERCOM_H */
