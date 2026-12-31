#include "config_codec.h"
#include "custom_pattern.h"

#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void append_escaped(char *dst, size_t cap, size_t *pos, const char *src)
{
    for (size_t i = 0; src && src[i] != '\0'; ++i) {
        unsigned char c = (unsigned char)src[i];
        if (c == '"' || c == '\\') {
            if (*pos + 2u < cap) {
                dst[(*pos)++] = '\\';
                dst[(*pos)++] = (char)c;
            }
        } else if (c >= 0x20u && c <= 0x7Eu) {
            if (*pos + 1u < cap) {
                dst[(*pos)++] = (char)c;
            }
        }
    }
}

size_t config_codec_to_json(const clock_config_t *cfg, char *buf, size_t buf_cap)
{
    if (!cfg || !buf || buf_cap < 256u) {
        return 0u;
    }

    char tz_esc[CLOCK_TZ_MAX_LEN * 2u];
    char ntp_esc[CLOCK_NTP_MAX_LEN * 2u];
    size_t tz_pos = 0u;
    size_t ntp_pos = 0u;
    append_escaped(tz_esc, sizeof(tz_esc), &tz_pos, cfg->tz_posix);
    tz_esc[tz_pos] = '\0';
    append_escaped(ntp_esc, sizeof(ntp_esc), &ntp_pos, cfg->ntp_server);
    ntp_esc[ntp_pos] = '\0';

    int n = snprintf(
        buf,
        buf_cap,
        "{"
        "\"mode\":%u,"
        "\"clock_style\":%u,"
        "\"anim_id\":%u,"
        "\"brightness\":%u,"
        "\"max_current_ma\":%u,"
        "\"primary_color\":\"#%02x%02x%02x\","
        "\"secondary_color\":\"#%02x%02x%02x\","
        "\"bg_color\":\"#%02x%02x%02x\","
        "\"use_24h\":%s,"
        "\"show_seconds\":%s,"
        "\"blink_colon\":%s,"
        "\"anim_speed\":%u,"
        "\"serpentine\":%s,"
        "\"vertical_major\":%s,"
        "\"origin\":%u,"
        "\"rotation_90\":%u,"
        "\"tz_posix\":\"%s\","
        "\"ntp_server\":\"%s\""
        "}",
        (unsigned)cfg->mode,
        (unsigned)cfg->clock_style,
        (unsigned)cfg->anim_id,
        (unsigned)cfg->brightness,
        (unsigned)cfg->max_current_ma,
        (unsigned)cfg->primary_color.r, (unsigned)cfg->primary_color.g, (unsigned)cfg->primary_color.b,
        (unsigned)cfg->secondary_color.r, (unsigned)cfg->secondary_color.g, (unsigned)cfg->secondary_color.b,
        (unsigned)cfg->bg_color.r, (unsigned)cfg->bg_color.g, (unsigned)cfg->bg_color.b,
        cfg->use_24h ? "true" : "false",
        cfg->show_seconds ? "true" : "false",
        cfg->blink_colon ? "true" : "false",
        (unsigned)cfg->anim_speed,
        cfg->layout.serpentine ? "true" : "false",
        cfg->layout.vertical_major ? "true" : "false",
        (unsigned)cfg->layout.origin,
        (unsigned)cfg->layout.rotation_90,
        tz_esc,
        ntp_esc
    );

    if (n < 0 || (size_t)n >= buf_cap) {
        return 0u;
    }
    return (size_t)n;
}

static size_t skip_ws(const char *s, size_t len, size_t pos)
{
    while (pos < len && isspace((unsigned char)s[pos])) {
        ++pos;
    }
    return pos;
}

/* Locate the start of the JSON value for a top-level key in a flat JSON object. */
static bool find_key_value(const char *json, size_t len, const char *key, size_t *out_val_pos)
{
    if (!json || !key || len < 2u) {
        return false;
    }
    size_t key_len = strlen(key);
    size_t pos = skip_ws(json, len, 0u);
    if (pos >= len || json[pos] != '{') {
        return false;
    }
    ++pos;

    int depth = 1;
    while (pos < len && depth > 0) {
        pos = skip_ws(json, len, pos);
        if (pos >= len) {
            break;
        }
        if (json[pos] == '}') {
            break;
        }
        if (json[pos] == ',') {
            ++pos;
            continue;
        }
        if (json[pos] != '"') {
            return false;
        }
        ++pos;
        size_t kstart = pos;
        while (pos < len && json[pos] != '"') {
            if (json[pos] == '\\' && pos + 1u < len) {
                pos += 2u;
            } else {
                ++pos;
            }
        }
        if (pos >= len) {
            return false;
        }
        size_t klen = pos - kstart;
        bool matched = (depth == 1 && klen == key_len && memcmp(json + kstart, key, key_len) == 0);
        ++pos; /* closing quote */
        pos = skip_ws(json, len, pos);
        if (pos >= len || json[pos] != ':') {
            return false;
        }
        ++pos;
        pos = skip_ws(json, len, pos);
        if (pos >= len) {
            return false;
        }
        if (matched) {
            *out_val_pos = pos;
            return true;
        }
        /* Skip unmatched value cleanly */
        if (json[pos] == '"') {
            ++pos;
            while (pos < len && json[pos] != '"') {
                if (json[pos] == '\\' && pos + 1u < len) {
                    pos += 2u;
                } else {
                    ++pos;
                }
            }
            if (pos < len) {
                ++pos;
            }
        } else if (json[pos] == '{' || json[pos] == '[') {
            char open = json[pos];
            char close = (open == '{') ? '}' : ']';
            int nested = 1;
            ++pos;
            while (pos < len && nested > 0) {
                if (json[pos] == '"') {
                    ++pos;
                    while (pos < len && json[pos] != '"') {
                        if (json[pos] == '\\' && pos + 1u < len) {
                            pos += 2u;
                        } else {
                            ++pos;
                        }
                    }
                } else if (json[pos] == open) {
                    ++nested;
                } else if (json[pos] == close) {
                    --nested;
                }
                if (pos < len) {
                    ++pos;
                }
            }
        } else {
            while (pos < len && json[pos] != ',' && json[pos] != '}' && !isspace((unsigned char)json[pos])) {
                ++pos;
            }
        }
    }
    return false;
}

bool config_codec_json_get_string(const char *json,
                                  size_t json_len,
                                  const char *key,
                                  char *out,
                                  size_t out_cap)
{
    if (!out || out_cap == 0u) {
        return false;
    }
    size_t pos = 0u;
    if (!find_key_value(json, json_len, key, &pos) || json[pos] != '"') {
        return false;
    }
    ++pos;
    size_t w = 0u;
    while (pos < json_len && json[pos] != '"') {
        char c = json[pos++];
        if (c == '\\' && pos < json_len) {
            char esc = json[pos++];
            switch (esc) {
                case '"':  c = '"'; break;
                case '\\': c = '\\'; break;
                case '/':  c = '/'; break;
                case 'n':  c = '\n'; break;
                case 'r':  c = '\r'; break;
                case 't':  c = '\t'; break;
                default:   c = esc; break;
            }
        }
        if (w + 1u < out_cap) {
            out[w++] = c;
        }
    }
    if (pos >= json_len || json[pos] != '"') {
        return false;
    }
    out[w] = '\0';
    return true;
}

bool config_codec_json_get_int(const char *json,
                               size_t json_len,
                               const char *key,
                               int32_t *out_val)
{
    if (!out_val) {
        return false;
    }
    size_t pos = 0u;
    if (!find_key_value(json, json_len, key, &pos)) {
        return false;
    }
    char tmp[32];
    size_t w = 0u;
    if (pos < json_len && json[pos] == '-') {
        tmp[w++] = json[pos++];
    }
    size_t digits = 0u;
    while (pos < json_len && isdigit((unsigned char)json[pos]) && w + 1u < sizeof(tmp)) {
        tmp[w++] = json[pos++];
        ++digits;
    }
    if (digits == 0u) {
        return false;
    }
    tmp[w] = '\0';
    *out_val = (int32_t)strtol(tmp, NULL, 10);
    return true;
}

bool config_codec_json_get_bool(const char *json,
                                size_t json_len,
                                const char *key,
                                bool *out_val)
{
    if (!out_val) {
        return false;
    }
    size_t pos = 0u;
    if (!find_key_value(json, json_len, key, &pos)) {
        return false;
    }
    if (pos + 4u <= json_len && memcmp(json + pos, "true", 4u) == 0) {
        *out_val = true;
        return true;
    }
    if (pos + 5u <= json_len && memcmp(json + pos, "false", 5u) == 0) {
        *out_val = false;
        return true;
    }
    return false;
}

bool config_codec_apply_json_patch(clock_config_t *cfg, const char *json, size_t json_len)
{
    if (!cfg || !json || json_len < 2u) {
        return false;
    }
    size_t start = skip_ws(json, json_len, 0u);
    if (start >= json_len || json[start] != '{') {
        return false;
    }

    int32_t iv = 0;
    bool bv = false;
    char sv[CLOCK_NTP_MAX_LEN];
    clock_rgb_t col;

    if (config_codec_json_get_int(json, json_len, "mode", &iv)) {
        cfg->mode = (clock_mode_t)iv;
    }
    if (config_codec_json_get_int(json, json_len, "clock_style", &iv)) {
        cfg->clock_style = (clock_style_t)iv;
    }
    if (config_codec_json_get_int(json, json_len, "anim_id", &iv)) {
        cfg->anim_id = (clock_anim_t)iv;
    }
    if (config_codec_json_get_int(json, json_len, "brightness", &iv)) {
        if (iv < 0) iv = 0;
        if (iv > 255) iv = 255;
        cfg->brightness = (uint8_t)iv;
    }
    if (config_codec_json_get_int(json, json_len, "max_current_ma", &iv)) {
        if (iv < 0) iv = 0;
        if (iv > 65535) iv = 65535;
        cfg->max_current_ma = (uint16_t)iv;
    }
    if (config_codec_json_get_string(json, json_len, "primary_color", sv, sizeof(sv)) &&
        clock_parse_hex_color(sv, &col)) {
        cfg->primary_color = col;
    }
    if (config_codec_json_get_string(json, json_len, "secondary_color", sv, sizeof(sv)) &&
        clock_parse_hex_color(sv, &col)) {
        cfg->secondary_color = col;
    }
    if (config_codec_json_get_string(json, json_len, "bg_color", sv, sizeof(sv)) &&
        clock_parse_hex_color(sv, &col)) {
        cfg->bg_color = col;
    }
    if (config_codec_json_get_bool(json, json_len, "use_24h", &bv)) {
        cfg->use_24h = bv;
    }
    if (config_codec_json_get_bool(json, json_len, "show_seconds", &bv)) {
        cfg->show_seconds = bv;
    }
    if (config_codec_json_get_bool(json, json_len, "blink_colon", &bv)) {
        cfg->blink_colon = bv;
    }
    if (config_codec_json_get_int(json, json_len, "anim_speed", &iv)) {
        if (iv < 1) iv = 1;
        if (iv > 10) iv = 10;
        cfg->anim_speed = (uint8_t)iv;
    }
    if (config_codec_json_get_bool(json, json_len, "serpentine", &bv)) {
        cfg->layout.serpentine = bv;
    }
    if (config_codec_json_get_bool(json, json_len, "vertical_major", &bv)) {
        cfg->layout.vertical_major = bv;
    }
    if (config_codec_json_get_int(json, json_len, "origin", &iv)) {
        cfg->layout.origin = (matrix_origin_t)iv;
    }
    if (config_codec_json_get_int(json, json_len, "rotation_90", &iv)) {
        cfg->layout.rotation_90 = (uint8_t)(iv & 3);
    }
    if (config_codec_json_get_string(json, json_len, "tz_posix", sv, sizeof(sv)) && sv[0] != '\0') {
        strncpy(cfg->tz_posix, sv, sizeof(cfg->tz_posix) - 1u);
        cfg->tz_posix[sizeof(cfg->tz_posix) - 1u] = '\0';
    }
    if (config_codec_json_get_string(json, json_len, "ntp_server", sv, sizeof(sv)) && sv[0] != '\0') {
        strncpy(cfg->ntp_server, sv, sizeof(cfg->ntp_server) - 1u);
        cfg->ntp_server[sizeof(cfg->ntp_server) - 1u] = '\0';
    }

    clock_config_clamp(cfg);
    return true;
}
