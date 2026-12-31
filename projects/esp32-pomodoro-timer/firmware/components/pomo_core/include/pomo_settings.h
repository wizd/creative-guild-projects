// User settings: defaults, form parsing with validation, JSON output.
#pragma once
#include <stdbool.h>
#include <stddef.h>
#include "pomo_timer.h"

typedef struct {
    pomo_plan_t plan;
    uint8_t brightness; // LED ring, 0..100 %
    uint8_t volume;     // buzzer, 0..100 %
    char ssid[33];
    char password[65];
    char tz[48];  // POSIX TZ, e.g. "CST-8"
    char ntp[64];
} settings_t;

void settings_defaults(settings_t *s);

// Values restored from flash may be from another firmware version.
bool settings_valid(const settings_t *s);

// Apply an application/x-www-form-urlencoded body. All or nothing: on error *s is
// untouched and *error names the offending field. An empty password keeps the stored
// one as long as the SSID does not change; "forget_wifi=1" clears both.
bool settings_parse_form(settings_t *s, const char *body, const char **error);

// Never includes the password. Returns the length, or 0 if it does not fit.
size_t settings_to_json(const settings_t *s, char *out, size_t size);

// Append `text` as a quoted JSON string. Returns bytes written, 0 if it does not fit.
size_t json_quote(char *out, size_t size, const char *text);
