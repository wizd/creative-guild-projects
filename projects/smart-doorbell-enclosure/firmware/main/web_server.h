#ifndef WEB_SERVER_H
#define WEB_SERVER_H

#include "esp_err.h"
#include "ring_led.h"
#include "visitor_log.h"
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    bool     pir_enabled;
    uint32_t pir_cooldown_s;
    uint8_t  flash_pct;
    uint8_t  led_brightness;
    uint8_t  speaker_volume;
    bool     intercom_half_duplex;
} doorbell_runtime_settings_t;

typedef struct {
    esp_err_t (*trigger_capture)(visitor_event_type_t type, const char *note, visitor_record_t *out_rec);
    esp_err_t (*trigger_chime)(void);
    void      (*get_settings)(doorbell_runtime_settings_t *out);
    esp_err_t (*set_settings)(const doorbell_runtime_settings_t *in);
    void      (*set_led_override)(ring_pattern_t pattern, uint32_t duration_ms);
    ring_pattern_t (*get_led_pattern)(void);
} web_server_hooks_t;

/** Start Port 80 (UI + REST API + WS /ws/events + WS /ws/audio) and Port 81 (MJPEG /stream). */
esp_err_t web_server_start(const web_server_hooks_t *hooks);

/** Broadcast a visitor or status event JSON message to connected /ws/events clients. */
void web_server_broadcast_event(const char *json_payload);

/** Send a binary PCM16 microphone frame to active /ws/audio client. */
void web_server_send_audio_pcm(const int16_t *pcm, size_t samples);

#ifdef __cplusplus
}
#endif

#endif /* WEB_SERVER_H */
