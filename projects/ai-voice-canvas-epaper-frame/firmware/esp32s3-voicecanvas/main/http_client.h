#ifndef VOICECANVAS_HTTP_CLIENT_H
#define VOICECANVAS_HTTP_CLIENT_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "esp_err.h"

typedef struct {
    bool     has_update;       /* false when server responds 304 Not Modified */
    uint32_t sleep_seconds;
    char     etag[80];
} vc_poll_result_t;

esp_err_t vc_http_upload_voice_wav(const uint8_t *wav_buf, size_t wav_len, uint32_t *out_sleep_sec);
esp_err_t vc_http_poll_next_frame(const char *current_etag, vc_poll_result_t *out_result);
esp_err_t vc_http_download_epd6(uint8_t *dst_buf, size_t dst_cap, size_t *out_len);
esp_err_t vc_http_post_telemetry(uint16_t battery_mv, uint8_t battery_pct, int rssi, const char *wake_reason);

#endif /* VOICECANVAS_HTTP_CLIENT_H */
