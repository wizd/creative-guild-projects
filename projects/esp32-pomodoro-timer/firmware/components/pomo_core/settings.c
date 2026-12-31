#include "pomo_settings.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void settings_defaults(settings_t *s)
{
    *s = (settings_t){
        .plan = {.minutes = {25, 5, 15}, .rounds = 4},
        .brightness = 40,
        .volume = 80,
        .tz = "CST-8",
        .ntp = "ntp.aliyun.com",
    };
}

static bool in_range(int v, int lo, int hi) { return v >= lo && v <= hi; }

static bool terminated(const char *s, size_t size) { return memchr(s, 0, size) != NULL; }

bool settings_valid(const settings_t *s)
{
    for (int i = 0; i < 3; i++)
        if (!in_range(s->plan.minutes[i], POMO_MIN_MINUTES, POMO_MAX_MINUTES))
            return false;
    return in_range(s->plan.rounds, 1, POMO_MAX_ROUNDS) && s->brightness <= 100 && s->volume <= 100 &&
           terminated(s->ssid, sizeof s->ssid) && terminated(s->password, sizeof s->password) &&
           terminated(s->tz, sizeof s->tz) && terminated(s->ntp, sizeof s->ntp) && s->tz[0] && s->ntp[0];
}

static int hex(char c)
{
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

// Decode one form value up to '&'. False if malformed, too long or containing control characters.
static bool decode(const char *in, size_t len, char *out, size_t size)
{
    size_t n = 0;
    for (size_t i = 0; i < len; i++) {
        int c = (unsigned char)in[i];
        if (c == '+') {
            c = ' ';
        } else if (c == '%') {
            int hi, lo;
            if (i + 2 >= len || (hi = hex(in[i + 1])) < 0 || (lo = hex(in[i + 2])) < 0)
                return false;
            c = hi << 4 | lo;
            i += 2;
        }
        if (c < 0x20 || c == 0x7f || n + 1 >= size)
            return false;
        out[n++] = c;
    }
    out[n] = 0;
    return true;
}

static bool parse_int(const char *text, int lo, int hi, int *out)
{
    char *end;
    long v = strtol(text, &end, 10);
    if (end == text || *end || v < lo || v > hi)
        return false;
    *out = v;
    return true;
}

bool settings_parse_form(settings_t *s, const char *body, const char **error)
{
    static const struct { const char *key; size_t offset; int lo, hi; } numbers[] = {
        {"work", offsetof(settings_t, plan.minutes[POMO_WORK]), POMO_MIN_MINUTES, POMO_MAX_MINUTES},
        {"short", offsetof(settings_t, plan.minutes[POMO_SHORT]), POMO_MIN_MINUTES, POMO_MAX_MINUTES},
        {"long", offsetof(settings_t, plan.minutes[POMO_LONG]), POMO_MIN_MINUTES, POMO_MAX_MINUTES},
        {"rounds", offsetof(settings_t, plan.rounds), 1, POMO_MAX_ROUNDS},
        {"brightness", offsetof(settings_t, brightness), 0, 100},
        {"volume", offsetof(settings_t, volume), 0, 100},
    };
    static const struct { const char *key; size_t offset, size; } strings[] = {
        {"ssid", offsetof(settings_t, ssid), sizeof s->ssid},
        {"password", offsetof(settings_t, password), sizeof s->password},
        {"tz", offsetof(settings_t, tz), sizeof s->tz},
        {"ntp", offsetof(settings_t, ntp), sizeof s->ntp},
    };
    settings_t next = *s;
    bool forget = false, password_given = false;

    while (*body) {
        size_t pair = strcspn(body, "&"), key = strcspn(body, "=&");
        const char *value = body + key + (key < pair);
        size_t value_len = body + pair - value;
        char text[sizeof s->password];
        bool ok = decode(value, value_len, text, sizeof text);

        #define IS(name) (key == strlen(name) && !memcmp(body, name, key))
        for (size_t i = 0; i < sizeof numbers / sizeof *numbers; i++) {
            int v;
            if (!IS(numbers[i].key))
                continue;
            if (!ok || !parse_int(text, numbers[i].lo, numbers[i].hi, &v)) {
                *error = numbers[i].key;
                return false;
            }
            *((uint8_t *)&next + numbers[i].offset) = v;
        }
        for (size_t i = 0; i < sizeof strings / sizeof *strings; i++) {
            if (!IS(strings[i].key))
                continue;
            if (!ok || strlen(text) >= strings[i].size) {
                *error = strings[i].key;
                return false;
            }
            if (IS("password")) {
                if (!text[0])
                    continue;
                password_given = true;
            }
            strcpy((char *)&next + strings[i].offset, text);
        }
        if (IS("auto_start"))
            next.plan.auto_start = ok && !strcmp(text, "1");
        if (IS("forget_wifi"))
            forget = ok && !strcmp(text, "1");
        #undef IS
        body += pair + (body[pair] == '&');
    }

    if (strcmp(next.ssid, s->ssid) && !password_given)
        next.password[0] = 0; // the old password belongs to the old network
    if (forget)
        next.ssid[0] = next.password[0] = 0;
    if (next.password[0] && strlen(next.password) < 8) {
        *error = "password";
        return false;
    }
    if (!next.tz[0] || !next.ntp[0]) {
        *error = next.tz[0] ? "ntp" : "tz";
        return false;
    }
    *s = next;
    return true;
}

size_t json_quote(char *out, size_t size, const char *text)
{
    size_t n = 0;
    #define PUT(c) do { if (n + 1 >= size) return 0; out[n++] = (c); } while (0)
    PUT('"');
    for (; *text; text++) {
        unsigned char c = *text;
        if (c == '"' || c == '\\')
            PUT('\\');
        PUT(c < 0x20 ? ' ' : c);
    }
    PUT('"');
    #undef PUT
    out[n] = 0;
    return n;
}

size_t settings_to_json(const settings_t *s, char *out, size_t size)
{
    // Worst case every character is escaped.
    char ssid[2 * sizeof s->ssid + 2], tz[2 * sizeof s->tz + 2], ntp[2 * sizeof s->ntp + 2];
    json_quote(ssid, sizeof ssid, s->ssid);
    json_quote(tz, sizeof tz, s->tz);
    json_quote(ntp, sizeof ntp, s->ntp);
    int n = snprintf(out, size,
                     "{\"work\":%d,\"short\":%d,\"long\":%d,\"rounds\":%d,\"auto_start\":%s,\"brightness\":%d,"
                     "\"volume\":%d,\"ssid\":%s,\"has_password\":%s,\"tz\":%s,\"ntp\":%s}",
                     s->plan.minutes[POMO_WORK], s->plan.minutes[POMO_SHORT], s->plan.minutes[POMO_LONG],
                     s->plan.rounds, s->plan.auto_start ? "true" : "false", s->brightness, s->volume, ssid,
                     s->password[0] ? "true" : "false", tz, ntp);
    return n > 0 && (size_t)n < size ? n : 0;
}
