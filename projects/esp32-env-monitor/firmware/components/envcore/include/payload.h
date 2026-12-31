#pragma once
#include <stdbool.h>
#include <stddef.h>
#include "aqi.h"
#include "sample.h"

/* Bounded string builder. After overflow `ok` is false and the text must not be sent. */
typedef struct { char *p; size_t cap, len; bool ok; } sbuf_t;
void sb_init(sbuf_t *b, char *mem, size_t cap);
void sb_printf(sbuf_t *b, const char *fmt, ...) __attribute__((format(printf, 2, 3)));
void sb_json_str(sbuf_t *b, const char *s);                 /* quoted and escaped */
void sb_json_num(sbuf_t *b, const char *key, float v, int decimals); /* "key":1.2 or "key":null */

typedef struct {
    const char *device_id; /* e.g. envmon-a1b2c3 */
    const char *name;      /* friendly name */
    const char *base;      /* MQTT base topic */
    const char *version, *url;
} device_info_t;

extern const uint8_t channel_decimals[CH_COUNT];

/* Shared by GET /api/v1/now and the MQTT state topic. Writes fields without the outer braces. */
void payload_sample_fields(sbuf_t *b, const sample_t *s, aqi_std_t std);
/* InfluxDB line protocol, no timestamp. Leaves the buffer empty if no field is valid. */
void payload_influx(sbuf_t *b, const char *device_id, const sample_t *s);
/* Home Assistant MQTT discovery. idx 0..HA_ENTITY_COUNT-1. */
#define HA_ENTITY_COUNT 8
void payload_ha_topic(sbuf_t *b, const device_info_t *d, int idx);
void payload_ha_config(sbuf_t *b, const device_info_t *d, int idx, int expire_s);

bool valid_hostname(const char *s);
bool valid_mqtt_uri(const char *s); /* "" (disabled), mqtt://, mqtts://, ws://, wss:// */
bool valid_topic(const char *s);    /* publish topic: no wildcards, no empty ends */
