#ifndef NOTIFY_CODEC_H
#define NOTIFY_CODEC_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    NOTIFY_PROVIDER_NONE       = 0,
    NOTIFY_PROVIDER_WEBHOOK    = 1, /* Generic JSON HTTP POST */
    NOTIFY_PROVIDER_BARK       = 2, /* Bark iOS push JSON POST */
    NOTIFY_PROVIDER_TELEGRAM   = 3, /* Telegram Bot sendMessage JSON POST */
    NOTIFY_PROVIDER_SERVERCHAN = 4, /* ServerChan Turbo JSON POST */
    NOTIFY_PROVIDER_NTFY       = 5, /* ntfy.sh plain/JSON push */
} notify_provider_t;

typedef struct {
    notify_provider_t provider;
    char endpoint_url[192];
    char chat_id[64];          /* Telegram chat_id or ntfy topic */
    char auth_token[128];      /* Bearer token or Bark device key (never logged) */
    char device_name[48];      /* Friendly doorbell label */
    bool notify_on_button;
    bool notify_on_pir;
} notify_config_t;

typedef struct {
    char     event_id[32];
    char     event_type[16];   /* "button" | "pir" | "manual" */
    uint64_t timestamp_s;
    char     photo_url[160];   /* Local LAN URL e.g. http://192.168.1.50/api/events/.../photo */
    uint32_t image_bytes;
} notify_event_t;

const char *notify_provider_str(notify_provider_t p);
bool notify_provider_from_str(const char *s, notify_provider_t *out);

/**
 * Format HTTP POST body (JSON or text depending on provider) into `out_body`.
 * Sets `*out_content_type` to appropriate MIME type.
 * Returns bytes written, or -1 if buffer too small / invalid config.
 */
int notify_build_payload(const notify_config_t *cfg,
                         const notify_event_t *evt,
                         char *out_body,
                         size_t body_cap,
                         const char **out_content_type);

#ifdef __cplusplus
}
#endif

#endif /* NOTIFY_CODEC_H */
