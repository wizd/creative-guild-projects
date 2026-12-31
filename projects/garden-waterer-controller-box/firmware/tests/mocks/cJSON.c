#include "cJSON.h"

#include <ctype.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static cJSON *alloc_node(int type) {
    cJSON *n = calloc(1, sizeof(cJSON));
    if (n) n->type = type;
    return n;
}

static char *dup_str(const char *s) {
    if (!s) return NULL;
    size_t len = strlen(s);
    char *out = malloc(len + 1);
    if (out) memcpy(out, s, len + 1);
    return out;
}

void cJSON_Delete(cJSON *item) {
    while (item) {
        cJSON *next = item->next;
        if (item->child) cJSON_Delete(item->child);
        free(item->valuestring);
        free(item->string);
        free(item);
        item = next;
    }
}

cJSON *cJSON_CreateObject(void) { return alloc_node(cJSON_Object); }
cJSON *cJSON_CreateArray(void)  { return alloc_node(cJSON_Array); }
cJSON *cJSON_CreateNull(void)   { return alloc_node(cJSON_NULL); }
cJSON *cJSON_CreateBool(int b)  { return alloc_node(b ? cJSON_True : cJSON_False); }

cJSON *cJSON_CreateNumber(double num) {
    cJSON *n = alloc_node(cJSON_Number);
    if (n) {
        n->valuedouble = num;
        n->valueint = (int)num;
    }
    return n;
}

cJSON *cJSON_CreateString(const char *string) {
    cJSON *n = alloc_node(cJSON_String);
    if (n) n->valuestring = dup_str(string ? string : "");
    return n;
}

int cJSON_AddItemToArray(cJSON *array, cJSON *item) {
    if (!array || !item) return 0;
    if (!array->child) {
        array->child = item;
    } else {
        cJSON *c = array->child;
        while (c->next) c = c->next;
        c->next = item;
        item->prev = c;
    }
    return 1;
}

int cJSON_AddItemToObject(cJSON *object, const char *string, cJSON *item) {
    if (!object || !string || !item) return 0;
    free(item->string);
    item->string = dup_str(string);
    return cJSON_AddItemToArray(object, item);
}

cJSON *cJSON_AddStringToObject(cJSON *object, const char *name, const char *string) {
    cJSON *item = cJSON_CreateString(string);
    if (item && cJSON_AddItemToObject(object, name, item)) return item;
    cJSON_Delete(item);
    return NULL;
}

cJSON *cJSON_AddNumberToObject(cJSON *object, const char *name, double number) {
    cJSON *item = cJSON_CreateNumber(number);
    if (item && cJSON_AddItemToObject(object, name, item)) return item;
    cJSON_Delete(item);
    return NULL;
}

cJSON *cJSON_AddBoolToObject(cJSON *object, const char *name, int boolean) {
    cJSON *item = cJSON_CreateBool(boolean);
    if (item && cJSON_AddItemToObject(object, name, item)) return item;
    cJSON_Delete(item);
    return NULL;
}

cJSON *cJSON_GetObjectItemCaseSensitive(const cJSON *object, const char *string) {
    if (!object || !string) return NULL;
    for (cJSON *c = object->child; c; c = c->next) {
        if (c->string && strcmp(c->string, string) == 0) return c;
    }
    return NULL;
}

int cJSON_GetArraySize(const cJSON *array) {
    int count = 0;
    if (!array) return 0;
    for (cJSON *c = array->child; c; c = c->next) count++;
    return count;
}

cJSON *cJSON_GetArrayItem(const cJSON *array, int index) {
    if (!array || index < 0) return NULL;
    cJSON *c = array->child;
    while (c && index-- > 0) c = c->next;
    return c;
}

int cJSON_IsBool(const cJSON *item)   { return item && ((item->type & (cJSON_True | cJSON_False)) != 0); }
int cJSON_IsTrue(const cJSON *item)   { return item && ((item->type & cJSON_True) != 0); }
int cJSON_IsFalse(const cJSON *item)  { return item && ((item->type & cJSON_False) != 0); }
int cJSON_IsNumber(const cJSON *item) { return item && ((item->type & cJSON_Number) != 0); }
int cJSON_IsString(const cJSON *item) { return item && ((item->type & cJSON_String) != 0); }
int cJSON_IsArray(const cJSON *item)  { return item && ((item->type & cJSON_Array) != 0); }
int cJSON_IsObject(const cJSON *item) { return item && ((item->type & cJSON_Object) != 0); }

/* ---------- Parser ---------- */
static const char *skip_ws(const char *p) {
    while (p && (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n')) p++;
    return p;
}

static const char *parse_value(const char *p, cJSON **out);

static const char *parse_string_raw(const char *p, char **out) {
    if (*p != '"') return NULL;
    p++;
    size_t cap = 64, len = 0;
    char *buf = malloc(cap);
    if (!buf) return NULL;
    while (*p && *p != '"') {
        unsigned char ch = (unsigned char)*p++;
        if (ch == '\\') {
            if (!*p) { free(buf); return NULL; }
            char esc = *p++;
            switch (esc) {
                case '"':  ch = '"';  break;
                case '\\': ch = '\\'; break;
                case '/':  ch = '/';  break;
                case 'b':  ch = '\b'; break;
                case 'f':  ch = '\f'; break;
                case 'n':  ch = '\n'; break;
                case 'r':  ch = '\r'; break;
                case 't':  ch = '\t'; break;
                default:   ch = (unsigned char)esc; break;
            }
        }
        if (len + 2 >= cap) {
            cap *= 2;
            char *nb = realloc(buf, cap);
            if (!nb) { free(buf); return NULL; }
            buf = nb;
        }
        buf[len++] = (char)ch;
    }
    if (*p != '"') { free(buf); return NULL; }
    buf[len] = '\0';
    *out = buf;
    return p + 1;
}

static const char *parse_array(const char *p, cJSON **out) {
    cJSON *arr = cJSON_CreateArray();
    if (!arr) return NULL;
    p = skip_ws(p + 1);
    if (*p == ']') { *out = arr; return p + 1; }
    while (*p) {
        cJSON *elem = NULL;
        p = parse_value(p, &elem);
        if (!p) { cJSON_Delete(arr); return NULL; }
        cJSON_AddItemToArray(arr, elem);
        p = skip_ws(p);
        if (*p == ',') { p = skip_ws(p + 1); continue; }
        if (*p == ']') { *out = arr; return p + 1; }
        break;
    }
    cJSON_Delete(arr);
    return NULL;
}

static const char *parse_object(const char *p, cJSON **out) {
    cJSON *obj = cJSON_CreateObject();
    if (!obj) return NULL;
    p = skip_ws(p + 1);
    if (*p == '}') { *out = obj; return p + 1; }
    while (*p) {
        char *key = NULL;
        p = parse_string_raw(p, &key);
        if (!p) { cJSON_Delete(obj); return NULL; }
        p = skip_ws(p);
        if (*p != ':') { free(key); cJSON_Delete(obj); return NULL; }
        p = skip_ws(p + 1);
        cJSON *val = NULL;
        p = parse_value(p, &val);
        if (!p) { free(key); cJSON_Delete(obj); return NULL; }
        val->string = key;
        cJSON_AddItemToArray(obj, val);
        p = skip_ws(p);
        if (*p == ',') { p = skip_ws(p + 1); continue; }
        if (*p == '}') { *out = obj; return p + 1; }
        break;
    }
    cJSON_Delete(obj);
    return NULL;
}

static const char *parse_value(const char *p, cJSON **out) {
    p = skip_ws(p);
    if (!p || !*p) return NULL;
    if (*p == '{') return parse_object(p, out);
    if (*p == '[') return parse_array(p, out);
    if (*p == '"') {
        char *s = NULL;
        p = parse_string_raw(p, &s);
        if (!p) return NULL;
        cJSON *n = alloc_node(cJSON_String);
        if (!n) { free(s); return NULL; }
        n->valuestring = s;
        *out = n;
        return p;
    }
    if (strncmp(p, "true", 4) == 0)  { *out = cJSON_CreateBool(1); return p + 4; }
    if (strncmp(p, "false", 5) == 0) { *out = cJSON_CreateBool(0); return p + 5; }
    if (strncmp(p, "null", 4) == 0)  { *out = cJSON_CreateNull();  return p + 4; }
    if (*p == '-' || isdigit((unsigned char)*p)) {
        char *end = NULL;
        double d = strtod(p, &end);
        if (end == p) return NULL;
        *out = cJSON_CreateNumber(d);
        return end;
    }
    return NULL;
}

cJSON *cJSON_Parse(const char *value) {
    if (!value) return NULL;
    cJSON *root = NULL;
    const char *end = parse_value(value, &root);
    if (!end) return NULL;
    end = skip_ws(end);
    if (*end != '\0') {
        cJSON_Delete(root);
        return NULL;
    }
    return root;
}

/* ---------- Serializer ---------- */
typedef struct {
    char *data;
    size_t len;
    size_t cap;
} sbuf_t;

static void sb_append_n(sbuf_t *sb, const char *s, size_t n) {
    if (sb->len + n + 1 >= sb->cap) {
        size_t ncap = (sb->cap == 0) ? 256 : sb->cap * 2;
        while (ncap <= sb->len + n + 1) ncap *= 2;
        char *nd = realloc(sb->data, ncap);
        if (!nd) return;
        sb->data = nd;
        sb->cap = ncap;
    }
    memcpy(sb->data + sb->len, s, n);
    sb->len += n;
    sb->data[sb->len] = '\0';
}

static void sb_append(sbuf_t *sb, const char *s) {
    sb_append_n(sb, s, strlen(s));
}

static void sb_append_json_str(sbuf_t *sb, const char *s) {
    sb_append_n(sb, "\"", 1);
    if (s) {
        for (const unsigned char *p = (const unsigned char *)s; *p; p++) {
            switch (*p) {
                case '"':  sb_append(sb, "\\\""); break;
                case '\\': sb_append(sb, "\\\\"); break;
                case '\b': sb_append(sb, "\\b");  break;
                case '\f': sb_append(sb, "\\f");  break;
                case '\n': sb_append(sb, "\\n");  break;
                case '\r': sb_append(sb, "\\r");  break;
                case '\t': sb_append(sb, "\\t");  break;
                default:
                    if (*p < 0x20) {
                        char tmp[8];
                        snprintf(tmp, sizeof(tmp), "\\u%04x", *p);
                        sb_append(sb, tmp);
                    } else {
                        sb_append_n(sb, (const char *)p, 1);
                    }
                    break;
            }
        }
    }
    sb_append_n(sb, "\"", 1);
}

static void serialize_node(sbuf_t *sb, const cJSON *item) {
    if (!item) { sb_append(sb, "null"); return; }
    switch (item->type) {
        case cJSON_True:  sb_append(sb, "true");  break;
        case cJSON_False: sb_append(sb, "false"); break;
        case cJSON_NULL:  sb_append(sb, "null");  break;
        case cJSON_String:
            sb_append_json_str(sb, item->valuestring);
            break;
        case cJSON_Number: {
            char tmp[64];
            if (fabs(item->valuedouble - (double)(long long)item->valuedouble) < 1e-9 &&
                fabs(item->valuedouble) < 9e15) {
                snprintf(tmp, sizeof(tmp), "%lld", (long long)item->valuedouble);
            } else {
                snprintf(tmp, sizeof(tmp), "%.6g", item->valuedouble);
            }
            sb_append(sb, tmp);
            break;
        }
        case cJSON_Array:
            sb_append_n(sb, "[", 1);
            for (const cJSON *c = item->child; c; c = c->next) {
                serialize_node(sb, c);
                if (c->next) sb_append_n(sb, ",", 1);
            }
            sb_append_n(sb, "]", 1);
            break;
        case cJSON_Object:
            sb_append_n(sb, "{", 1);
            for (const cJSON *c = item->child; c; c = c->next) {
                sb_append_json_str(sb, c->string ? c->string : "");
                sb_append_n(sb, ":", 1);
                serialize_node(sb, c);
                if (c->next) sb_append_n(sb, ",", 1);
            }
            sb_append_n(sb, "}", 1);
            break;
        default:
            sb_append(sb, "null");
            break;
    }
}

char *cJSON_PrintUnformatted(const cJSON *item) {
    sbuf_t sb = {0};
    serialize_node(&sb, item);
    return sb.data;
}
