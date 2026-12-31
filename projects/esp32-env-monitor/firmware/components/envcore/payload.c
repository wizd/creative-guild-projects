#include "payload.h"
#include <ctype.h>
#include <math.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>

const uint8_t channel_decimals[CH_COUNT] = {2, 1, 1, 0, 1, 0};

void sb_init(sbuf_t *b, char *mem, size_t cap)
{
    *b = (sbuf_t){mem, cap, 0, cap > 0};
    if (cap) mem[0] = 0;
}

void sb_printf(sbuf_t *b, const char *fmt, ...)
{
    if (!b->ok) return;
    va_list ap;
    va_start(ap, fmt);
    int n = vsnprintf(b->p + b->len, b->cap - b->len, fmt, ap);
    va_end(ap);
    if (n < 0 || (size_t)n >= b->cap - b->len) {
        b->ok = false;
        b->p[b->len] = 0;
        return;
    }
    b->len += (size_t)n;
}

void sb_json_str(sbuf_t *b, const char *s)
{
    sb_printf(b, "\"");
    for (; *s; s++) {
        unsigned char c = (unsigned char)*s;
        if (c == '"' || c == '\\') sb_printf(b, "\\%c", c);
        else if (c < 0x20) sb_printf(b, "\\u%04x", c);
        else sb_printf(b, "%c", c);
    }
    sb_printf(b, "\"");
}

void sb_json_num(sbuf_t *b, const char *key, float v, int dec)
{
    if (isnan(v)) sb_printf(b, "\"%s\":null", key);
    else sb_printf(b, "\"%s\":%.*f", key, dec, v);
}

void payload_sample_fields(sbuf_t *b, const sample_t *s, aqi_std_t std)
{
    for (int c = 0; c < CH_COUNT; c++) {
        sb_json_num(b, channel_key[c], s->v[c], channel_decimals[c]);
        sb_printf(b, ",");
    }
    sb_json_num(b, "pm1", s->pm1, 0);
    sb_printf(b, ",");
    sb_json_num(b, "pm10", s->pm10, 0);
    int aqi = isnan(s->v[CH_AQI]) ? -1 : (int)lroundf(s->v[CH_AQI]);
    sb_printf(b, ",\"aqi_level\":%d,\"aqi_standard\":\"%s\"", aqi_level(aqi), std == AQI_US ? "US EPA 2024" : "HJ 633-2026");
}

void payload_influx(sbuf_t *b, const char *id, const sample_t *s)
{
    bool any = false;
    sb_printf(b, "environment,device=%s ", id); /* id is [a-z0-9-], nothing to escape */
    for (int c = 0; c < CH_COUNT + 2; c++) {
        float v = c < CH_COUNT ? s->v[c] : c == CH_COUNT ? s->pm1 : s->pm10;
        if (isnan(v)) continue;
        sb_printf(b, "%s%s=%.*f", any ? "," : "", c < CH_COUNT ? channel_key[c] : c == CH_COUNT ? "pm1" : "pm10",
                  c < CH_COUNT ? channel_decimals[c] : 0, v);
        any = true;
    }
    if (!any) {
        b->len = 0;
        b->p[0] = 0;
    }
}

static const struct { const char *key, *name, *cls, *unit; uint8_t dec; } ha[HA_ENTITY_COUNT] = {
    {"temperature", "Temperature", "temperature", "°C", 1},
    {"humidity", "Humidity", "humidity", "%", 1},
    {"pressure", "Pressure", "atmospheric_pressure", "hPa", 1},
    {"pm25", "PM2.5", "pm25", "µg/m³", 0},
    {"illuminance", "Illuminance", "illuminance", "lx", 0},
    {"aqi", "Air quality index", "aqi", NULL, 0},
    {"pm1", "PM1", "pm1", "µg/m³", 0},
    {"pm10", "PM10", "pm10", "µg/m³", 0},
};

void payload_ha_topic(sbuf_t *b, const device_info_t *d, int i)
{
    sb_printf(b, "homeassistant/sensor/%s/%s/config", d->device_id, ha[i].key);
}

void payload_ha_config(sbuf_t *b, const device_info_t *d, int i, int expire_s)
{
    sb_printf(b, "{\"name\":\"%s\",\"unique_id\":\"%s_%s\",\"state_topic\":", ha[i].name, d->device_id, ha[i].key);
    char topic[96];
    sbuf_t t;
    sb_init(&t, topic, sizeof topic);
    sb_printf(&t, "%s/state", d->base);
    sb_json_str(b, topic);
    sb_init(&t, topic, sizeof topic);
    sb_printf(&t, "%s/status", d->base);
    sb_printf(b, ",\"availability_topic\":");
    sb_json_str(b, topic);
    sb_printf(b, ",\"value_template\":\"{{ value_json.%s }}\",\"device_class\":\"%s\",\"state_class\":\"measurement\","
                 "\"suggested_display_precision\":%d,\"expire_after\":%d", ha[i].key, ha[i].cls, ha[i].dec, expire_s);
    if (ha[i].unit) sb_printf(b, ",\"unit_of_measurement\":\"%s\"", ha[i].unit);
    sb_printf(b, ",\"device\":{\"identifiers\":[\"%s\"],\"name\":", d->device_id);
    sb_json_str(b, d->name);
    sb_printf(b, ",\"manufacturer\":\"EnvMon\",\"model\":\"EnvMon ESP32-S3\",\"sw_version\":\"%s\",\"configuration_url\":", d->version);
    sb_json_str(b, d->url);
    sb_printf(b, "}}");
}

bool valid_hostname(const char *s)
{
    size_t n = strlen(s);
    if (n < 1 || n > 31 || s[0] == '-' || s[n - 1] == '-') return false;
    for (; *s; s++) {
        if (!(islower((unsigned char)*s) || isdigit((unsigned char)*s) || *s == '-')) return false;
    }
    return true;
}

bool valid_mqtt_uri(const char *s)
{
    static const char *const scheme[] = {"mqtt://", "mqtts://", "ws://", "wss://"};
    if (!*s) return true;
    for (const char *p = s; *p; p++) {
        if ((unsigned char)*p <= ' ') return false;
    }
    for (size_t i = 0; i < sizeof scheme / sizeof *scheme; i++) {
        size_t n = strlen(scheme[i]);
        if (strncmp(s, scheme[i], n) == 0) return s[n] && s[n] != ':' && s[n] != '/';
    }
    return false;
}

bool valid_topic(const char *s)
{
    size_t n = strlen(s);
    if (n < 1 || n > 63 || s[0] == '/' || s[n - 1] == '/') return false;
    for (; *s; s++) {
        if ((unsigned char)*s <= ' ' || *s == '#' || *s == '+' || *s == '"' || *s == '\\') return false;
    }
    return true;
}
