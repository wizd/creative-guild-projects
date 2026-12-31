#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "payload.h"

typedef struct {
    char wifi_ssid[33], wifi_pass[64];
    char hostname[32];
    char mqtt_uri[128], mqtt_user[64], mqtt_pass[128], mqtt_topic[64];
    int32_t mqtt_interval; /* s */
    int32_t ha_discovery, influx;
    int32_t aqi_us;        /* 0 = HJ 633-2026, 1 = US EPA */
    int32_t pm_period;     /* min, 0 = continuous */
    int32_t temp_offset;   /* 0.1 C, added to the reading */
    int32_t oled_off;      /* min, 0 = never */
} settings_t;

extern settings_t settings;       /* read-only after settings_load(); changes need a restart */
extern char device_id[14];        /* envmon-a1b2c3 */
extern char admin_code[9];        /* shown on the OLED system page, also the setup AP password */

void settings_load(void);
void settings_factory_reset(void); /* erases Wi-Fi, MQTT and the admin code, then restarts */
/* Secrets are reported as "<key>_set": true/false, never in clear. */
void settings_to_json(sbuf_t *b);
/* Validates everything first and stores only if all fields are fine. Returns NULL or an error text. */
const char *settings_from_json(const char *json);
