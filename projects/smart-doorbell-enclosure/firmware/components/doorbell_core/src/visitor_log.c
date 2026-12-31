#include "visitor_log.h"

#include <ctype.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

const char *visitor_event_type_str(visitor_event_type_t type)
{
    switch (type) {
    case VISITOR_EVT_BUTTON: return "button";
    case VISITOR_EVT_PIR:    return "pir";
    case VISITOR_EVT_MANUAL: return "manual";
    default:                 return "unknown";
    }
}

bool visitor_event_type_from_str(const char *str, visitor_event_type_t *out)
{
    if (!str || !out) {
        return false;
    }
    if (strcmp(str, "button") == 0) {
        *out = VISITOR_EVT_BUTTON;
        return true;
    }
    if (strcmp(str, "pir") == 0) {
        *out = VISITOR_EVT_PIR;
        return true;
    }
    if (strcmp(str, "manual") == 0) {
        *out = VISITOR_EVT_MANUAL;
        return true;
    }
    return false;
}

bool visitor_make_id(uint64_t timestamp_s, uint32_t seq, char *id_out, size_t id_cap,
                     char *file_out, size_t file_cap)
{
    if (!id_out || id_cap < 8U || !file_out || file_cap < 16U) {
        return false;
    }
    int n1 = snprintf(id_out, id_cap, "%" PRIu64 "_%04" PRIu32, timestamp_s, seq % 10000U);
    if (n1 < 0 || (size_t)n1 >= id_cap) {
        return false;
    }
    int n2 = snprintf(file_out, file_cap, "evt_%s.jpg", id_out);
    if (n2 < 0 || (size_t)n2 >= file_cap) {
        return false;
    }
    return true;
}

bool visitor_id_is_safe(const char *id)
{
    if (!id || id[0] == '\0') {
        return false;
    }
    size_t len = 0;
    for (const char *p = id; *p != '\0'; ++p) {
        unsigned char ch = (unsigned char)*p;
        if (!(isalnum(ch) || ch == '_' || ch == '-')) {
            return false;
        }
        len++;
        if (len >= VISITOR_ID_MAX_LEN) {
            return false;
        }
    }
    return true;
}

int visitor_json_escape(const char *src, char *dst, size_t dst_cap)
{
    if (!src || !dst || dst_cap == 0) {
        return -1;
    }
    size_t w = 0;
    for (const unsigned char *p = (const unsigned char *)src; *p != '\0'; ++p) {
        const char *esc = NULL;
        char ubuf[7];
        switch (*p) {
        case '"':  esc = "\\\""; break;
        case '\\': esc = "\\\\"; break;
        case '\b': esc = "\\b";  break;
        case '\f': esc = "\\f";  break;
        case '\n': esc = "\\n";  break;
        case '\r': esc = "\\r";  break;
        case '\t': esc = "\\t";  break;
        default:
            if (*p < 0x20U) {
                snprintf(ubuf, sizeof(ubuf), "\\u%04x", (unsigned)*p);
                esc = ubuf;
            }
            break;
        }
        if (esc) {
            size_t elen = strlen(esc);
            if (w + elen >= dst_cap) {
                return -1;
            }
            memcpy(dst + w, esc, elen);
            w += elen;
        } else {
            if (w + 1U >= dst_cap) {
                return -1;
            }
            dst[w++] = (char)*p;
        }
    }
    dst[w] = '\0';
    return (int)w;
}

int visitor_record_to_json(const visitor_record_t *rec, char *out, size_t out_cap)
{
    if (!rec || !out || out_cap < 64U) {
        return -1;
    }
    char id_esc[VISITOR_ID_MAX_LEN * 2U];
    char file_esc[VISITOR_FILENAME_MAX_LEN * 2U];
    char note_esc[VISITOR_NOTE_MAX_LEN * 2U];

    if (visitor_json_escape(rec->id, id_esc, sizeof(id_esc)) < 0 ||
        visitor_json_escape(rec->filename, file_esc, sizeof(file_esc)) < 0 ||
        visitor_json_escape(rec->note, note_esc, sizeof(note_esc)) < 0) {
        return -1;
    }

    int n = snprintf(out, out_cap,
                     "{\"id\":\"%s\",\"type\":\"%s\",\"ts\":%" PRIu64
                     ",\"bytes\":%" PRIu32 ",\"file\":\"%s\",\"notified\":%s,\"note\":\"%s\"}",
                     id_esc,
                     visitor_event_type_str(rec->type),
                     rec->timestamp_s,
                     rec->image_bytes,
                     file_esc,
                     rec->notified ? "true" : "false",
                     note_esc);
    if (n < 0 || (size_t)n >= out_cap) {
        return -1;
    }
    return n;
}

/* Minimal, strict field extractors for single-line visitor JSONL */
static const char *find_json_key(const char *json, const char *key)
{
    char pattern[40];
    int n = snprintf(pattern, sizeof(pattern), "\"%s\":", key);
    if (n < 0 || (size_t)n >= sizeof(pattern)) {
        return NULL;
    }
    const char *p = strstr(json, pattern);
    if (!p) {
        return NULL;
    }
    p += (size_t)n;
    while (*p == ' ' || *p == '\t') {
        p++;
    }
    return p;
}

static bool extract_json_string(const char *json, const char *key, char *dst, size_t dst_cap)
{
    const char *p = find_json_key(json, key);
    if (!p || *p != '"' || !dst || dst_cap == 0) {
        return false;
    }
    p++;
    size_t w = 0;
    while (*p != '\0' && *p != '"') {
        char ch = *p++;
        if (ch == '\\') {
            if (*p == '\0') {
                return false;
            }
            char next = *p++;
            switch (next) {
            case '"':  ch = '"';  break;
            case '\\': ch = '\\'; break;
            case 'n':  ch = '\n'; break;
            case 'r':  ch = '\r'; break;
            case 't':  ch = '\t'; break;
            case 'b':  ch = '\b'; break;
            case 'f':  ch = '\f'; break;
            default:   ch = next; break;
            }
        }
        if (w + 1U >= dst_cap) {
            return false;
        }
        dst[w++] = ch;
    }
    if (*p != '"') {
        return false;
    }
    dst[w] = '\0';
    return true;
}

static bool extract_json_u64(const char *json, const char *key, uint64_t *out)
{
    const char *p = find_json_key(json, key);
    if (!p || !isdigit((unsigned char)*p) || !out) {
        return false;
    }
    char *end = NULL;
    unsigned long long val = strtoull(p, &end, 10);
    if (end == p) {
        return false;
    }
    *out = (uint64_t)val;
    return true;
}

static bool extract_json_bool(const char *json, const char *key, bool *out)
{
    const char *p = find_json_key(json, key);
    if (!p || !out) {
        return false;
    }
    if (strncmp(p, "true", 4) == 0) {
        *out = true;
        return true;
    }
    if (strncmp(p, "false", 5) == 0) {
        *out = false;
        return true;
    }
    return false;
}

bool visitor_record_from_json(const char *json_line, visitor_record_t *out)
{
    if (!json_line || !out) {
        return false;
    }
    memset(out, 0, sizeof(*out));
    char type_str[16] = {0};
    uint64_t bytes_u64 = 0;

    if (!extract_json_string(json_line, "id", out->id, sizeof(out->id)) ||
        !extract_json_string(json_line, "type", type_str, sizeof(type_str)) ||
        !visitor_event_type_from_str(type_str, &out->type) ||
        !extract_json_u64(json_line, "ts", &out->timestamp_s) ||
        !extract_json_u64(json_line, "bytes", &bytes_u64) ||
        !extract_json_string(json_line, "file", out->filename, sizeof(out->filename)) ||
        !extract_json_bool(json_line, "notified", &out->notified)) {
        return false;
    }
    out->image_bytes = (uint32_t)bytes_u64;
    /* note is optional */
    (void)extract_json_string(json_line, "note", out->note, sizeof(out->note));
    return visitor_id_is_safe(out->id);
}

size_t visitor_plan_eviction(const visitor_record_t *records,
                             size_t count,
                             size_t max_records,
                             uint64_t max_total_bytes,
                             uint32_t incoming_bytes)
{
    if (!records || count == 0) {
        return 0;
    }
    uint64_t total_bytes = 0;
    for (size_t i = 0; i < count; ++i) {
        total_bytes += records[i].image_bytes;
    }

    size_t evict = 0;
    while (evict < count) {
        size_t remaining = count - evict;
        bool over_count = (max_records > 0 && (remaining + 1U) > max_records);
        bool over_bytes = (max_total_bytes > 0 && (total_bytes + incoming_bytes) > max_total_bytes);
        if (!over_count && !over_bytes) {
            break;
        }
        total_bytes -= records[evict].image_bytes;
        evict++;
    }
    return evict;
}
