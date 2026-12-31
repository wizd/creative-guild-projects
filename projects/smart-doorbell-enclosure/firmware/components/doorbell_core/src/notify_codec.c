#include "notify_codec.h"
#include "visitor_log.h"

#include <inttypes.h>
#include <stdio.h>
#include <string.h>

const char *notify_provider_str(notify_provider_t p)
{
    switch (p) {
    case NOTIFY_PROVIDER_NONE:       return "none";
    case NOTIFY_PROVIDER_WEBHOOK:    return "webhook";
    case NOTIFY_PROVIDER_BARK:       return "bark";
    case NOTIFY_PROVIDER_TELEGRAM:   return "telegram";
    case NOTIFY_PROVIDER_SERVERCHAN: return "serverchan";
    case NOTIFY_PROVIDER_NTFY:       return "ntfy";
    default:                         return "none";
    }
}

bool notify_provider_from_str(const char *s, notify_provider_t *out)
{
    if (!s || !out) {
        return false;
    }
    if (strcmp(s, "none") == 0)       { *out = NOTIFY_PROVIDER_NONE;       return true; }
    if (strcmp(s, "webhook") == 0)    { *out = NOTIFY_PROVIDER_WEBHOOK;    return true; }
    if (strcmp(s, "bark") == 0)       { *out = NOTIFY_PROVIDER_BARK;       return true; }
    if (strcmp(s, "telegram") == 0)   { *out = NOTIFY_PROVIDER_TELEGRAM;   return true; }
    if (strcmp(s, "serverchan") == 0) { *out = NOTIFY_PROVIDER_SERVERCHAN; return true; }
    if (strcmp(s, "ntfy") == 0)       { *out = NOTIFY_PROVIDER_NTFY;       return true; }
    return false;
}

int notify_build_payload(const notify_config_t *cfg,
                         const notify_event_t *evt,
                         char *out_body,
                         size_t body_cap,
                         const char **out_content_type)
{
    if (!cfg || !evt || !out_body || body_cap < 64U || !out_content_type) {
        return -1;
    }
    if (cfg->provider == NOTIFY_PROVIDER_NONE) {
        return -1;
    }

    const char *dev   = cfg->device_name[0] ? cfg->device_name : "Guild-Doorbell";
    const char *title = (strcmp(evt->event_type, "pir") == 0)
                            ? "Doorbell Motion Detected"
                            : "Someone Rang the Doorbell";

    char dev_esc[96];
    char id_esc[64];
    char type_esc[32];
    char url_esc[320];
    char chat_esc[128];

    if (visitor_json_escape(dev, dev_esc, sizeof(dev_esc)) < 0 ||
        visitor_json_escape(evt->event_id, id_esc, sizeof(id_esc)) < 0 ||
        visitor_json_escape(evt->event_type, type_esc, sizeof(type_esc)) < 0 ||
        visitor_json_escape(evt->photo_url, url_esc, sizeof(url_esc)) < 0 ||
        visitor_json_escape(cfg->chat_id, chat_esc, sizeof(chat_esc)) < 0) {
        return -1;
    }

    int n = -1;
    switch (cfg->provider) {
    case NOTIFY_PROVIDER_BARK:
        *out_content_type = "application/json";
        n = snprintf(out_body, body_cap,
                     "{\"title\":\"%s (%s)\",\"body\":\"Event %s (%s) captured (%" PRIu32 " B)\","
                     "\"group\":\"doorbell\",\"sound\":\"bell\",\"url\":\"%s\"}",
                     title, dev_esc, id_esc, type_esc, evt->image_bytes, url_esc);
        break;

    case NOTIFY_PROVIDER_TELEGRAM:
        *out_content_type = "application/json";
        n = snprintf(out_body, body_cap,
                     "{\"chat_id\":\"%s\",\"text\":\"[%s] %s\\nEvent: %s (%s)\\nSnapshot: %s\"}",
                     chat_esc, dev_esc, title, id_esc, type_esc, url_esc);
        break;

    case NOTIFY_PROVIDER_SERVERCHAN:
        *out_content_type = "application/json";
        n = snprintf(out_body, body_cap,
                     "{\"title\":\"[%s] %s\",\"desp\":\"Event: `%s` (%s)\\n\\nSnapshot: %s\"}",
                     dev_esc, title, id_esc, type_esc, url_esc);
        break;

    case NOTIFY_PROVIDER_NTFY:
        *out_content_type = "text/plain; charset=utf-8";
        n = snprintf(out_body, body_cap,
                     "[%s] %s - event=%s type=%s snapshot=%s",
                     dev, title, evt->event_id, evt->event_type, evt->photo_url);
        break;

    case NOTIFY_PROVIDER_WEBHOOK:
    default:
        *out_content_type = "application/json";
        n = snprintf(out_body, body_cap,
                     "{\"device\":\"%s\",\"event_id\":\"%s\",\"event_type\":\"%s\","
                     "\"timestamp\":%" PRIu64 ",\"image_bytes\":%" PRIu32 ",\"photo_url\":\"%s\"}",
                     dev_esc, id_esc, type_esc, evt->timestamp_s, evt->image_bytes, url_esc);
        break;
    }

    if (n < 0 || (size_t)n >= body_cap) {
        return -1;
    }
    return n;
}
