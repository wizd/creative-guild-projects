#include "cJSON.h"

#include <ctype.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static char *dup_str(const char *s)
{
    if (!s) return NULL;
    size_t n = strlen(s) + 1;
    char *p = malloc(n);
    if (p) memcpy(p, s, n);
    return p;
}

static cJSON *new_node(int type)
{
    cJSON *n = calloc(1, sizeof(cJSON));
    if (n) n->type = type;
    return n;
}

cJSON *cJSON_CreateObject(void) { return new_node(cJSON_Object); }
cJSON *cJSON_CreateArray(void)  { return new_node(cJSON_Array); }
cJSON *cJSON_CreateNull(void)   { return new_node(cJSON_NULL); }
cJSON *cJSON_CreateBool(bool b) { return new_node(b ? cJSON_True : cJSON_False); }

cJSON *cJSON_CreateNumber(double num)
{
    cJSON *n = new_node(cJSON_Number);
    if (n) {
        n->valuedouble = num;
        n->valueint = (int)num;
    }
    return n;
}

cJSON *cJSON_CreateString(const char *string)
{
    cJSON *n = new_node(cJSON_String);
    if (n) n->valuestring = dup_str(string ? string : "");
    return n;
}

static bool append_child(cJSON *parent, cJSON *item)
{
    if (!parent || !item) return false;
    if (!parent->child) {
        parent->child = item;
    } else {
        cJSON *c = parent->child;
        while (c->next) c = c->next;
        c->next = item;
    }
    return true;
}

bool cJSON_AddItemToArray(cJSON *array, cJSON *item) { return append_child(array, item); }

bool cJSON_AddItemToObject(cJSON *object, const char *string, cJSON *item)
{
    if (!object || !string || !item) return false;
    free(item->string);
    item->string = dup_str(string);
    return append_child(object, item);
}

cJSON *cJSON_AddObjectToObject(cJSON *obj, const char *name)
{
    cJSON *n = cJSON_CreateObject();
    cJSON_AddItemToObject(obj, name, n);
    return n;
}
cJSON *cJSON_AddArrayToObject(cJSON *obj, const char *name)
{
    cJSON *n = cJSON_CreateArray();
    cJSON_AddItemToObject(obj, name, n);
    return n;
}
cJSON *cJSON_AddStringToObject(cJSON *obj, const char *name, const char *str)
{
    cJSON *n = cJSON_CreateString(str);
    cJSON_AddItemToObject(obj, name, n);
    return n;
}
cJSON *cJSON_AddNumberToObject(cJSON *obj, const char *name, double num)
{
    cJSON *n = cJSON_CreateNumber(num);
    cJSON_AddItemToObject(obj, name, n);
    return n;
}
cJSON *cJSON_AddBoolToObject(cJSON *obj, const char *name, bool b)
{
    cJSON *n = cJSON_CreateBool(b);
    cJSON_AddItemToObject(obj, name, n);
    return n;
}
cJSON *cJSON_AddNullToObject(cJSON *obj, const char *name)
{
    cJSON *n = cJSON_CreateNull();
    cJSON_AddItemToObject(obj, name, n);
    return n;
}

cJSON *cJSON_GetObjectItemCaseSensitive(const cJSON *object, const char *string)
{
    if (!object || !string) return NULL;
    for (cJSON *c = object->child; c; c = c->next) {
        if (c->string && strcmp(c->string, string) == 0) return c;
    }
    return NULL;
}

bool cJSON_IsNumber(const cJSON *item) { return item && item->type == cJSON_Number; }
bool cJSON_IsString(const cJSON *item) { return item && item->type == cJSON_String; }
bool cJSON_IsBool(const cJSON *item)   { return item && (item->type == cJSON_True || item->type == cJSON_False); }
bool cJSON_IsTrue(const cJSON *item)   { return item && item->type == cJSON_True; }

void cJSON_Delete(cJSON *item)
{
    while (item) {
        cJSON *next = item->next;
        if (item->child) cJSON_Delete(item->child);
        free(item->valuestring);
        free(item->string);
        free(item);
        item = next;
    }
}

/* --- Serializer --- */
typedef struct { char *buf; size_t len; size_t cap; } sbuf_t;

static void sb_append(sbuf_t *sb, const char *s, size_t n)
{
    if (sb->len + n + 1 > sb->cap) {
        size_t new_cap = sb->cap ? sb->cap * 2 : 256;
        while (new_cap < sb->len + n + 1) new_cap *= 2;
        char *nb = realloc(sb->buf, new_cap);
        if (!nb) return;
        sb->buf = nb;
        sb->cap = new_cap;
    }
    memcpy(sb->buf + sb->len, s, n);
    sb->len += n;
    sb->buf[sb->len] = '\0';
}

static void sb_str(sbuf_t *sb, const char *s)
{
    sb_append(sb, "\"", 1);
    for (const unsigned char *p = (const unsigned char *)s; *p; p++) {
        if (*p == '"' || *p == '\\') {
            char esc[2] = { '\\', (char)*p };
            sb_append(sb, esc, 2);
        } else if (*p == '\n') {
            sb_append(sb, "\\n", 2);
        } else {
            sb_append(sb, (const char *)p, 1);
        }
    }
    sb_append(sb, "\"", 1);
}

static void print_node(sbuf_t *sb, const cJSON *n)
{
    if (!n) return;
    switch (n->type) {
    case cJSON_NULL:  sb_append(sb, "null", 4); break;
    case cJSON_True:  sb_append(sb, "true", 4); break;
    case cJSON_False: sb_append(sb, "false", 5); break;
    case cJSON_Number: {
        char num[64];
        if (fabs(n->valuedouble - (double)(long long)n->valuedouble) < 1e-9) {
            snprintf(num, sizeof(num), "%lld", (long long)n->valuedouble);
        } else {
            snprintf(num, sizeof(num), "%.6g", n->valuedouble);
        }
        sb_append(sb, num, strlen(num));
        break;
    }
    case cJSON_String: sb_str(sb, n->valuestring ? n->valuestring : ""); break;
    case cJSON_Array:
        sb_append(sb, "[", 1);
        for (const cJSON *c = n->child; c; c = c->next) {
            print_node(sb, c);
            if (c->next) sb_append(sb, ",", 1);
        }
        sb_append(sb, "]", 1);
        break;
    case cJSON_Object:
        sb_append(sb, "{", 1);
        for (const cJSON *c = n->child; c; c = c->next) {
            sb_str(sb, c->string ? c->string : "");
            sb_append(sb, ":", 1);
            print_node(sb, c);
            if (c->next) sb_append(sb, ",", 1);
        }
        sb_append(sb, "}", 1);
        break;
    default: break;
    }
}

char *cJSON_PrintUnformatted(const cJSON *item)
{
    sbuf_t sb = {0};
    print_node(&sb, item);
    return sb.buf;
}

/* --- Recursive-descent JSON Parser --- */
static void skip_ws(const char **p) { while (**p && isspace((unsigned char)**p)) (*p)++; }

static char *parse_string_raw(const char **p)
{
    if (**p != '"') return NULL;
    (*p)++;
    sbuf_t sb = {0};
    sb_append(&sb, "", 0);
    while (**p && **p != '"') {
        if (**p == '\\' && (*p)[1]) {
            (*p)++;
            char c = **p;
            if (c == 'n') c = '\n';
            else if (c == 't') c = '\t';
            sb_append(&sb, &c, 1);
        } else {
            sb_append(&sb, *p, 1);
        }
        (*p)++;
    }
    if (**p != '"') { free(sb.buf); return NULL; }
    (*p)++;
    return sb.buf;
}

static cJSON *parse_value(const char **p);

static cJSON *parse_object(const char **p)
{
    (*p)++; /* '{' */
    cJSON *obj = cJSON_CreateObject();
    skip_ws(p);
    if (**p == '}') { (*p)++; return obj; }
    while (**p) {
        skip_ws(p);
        char *key = parse_string_raw(p);
        if (!key) { cJSON_Delete(obj); return NULL; }
        skip_ws(p);
        if (**p != ':') { free(key); cJSON_Delete(obj); return NULL; }
        (*p)++;
        skip_ws(p);
        cJSON *val = parse_value(p);
        if (!val) { free(key); cJSON_Delete(obj); return NULL; }
        cJSON_AddItemToObject(obj, key, val);
        free(key);
        skip_ws(p);
        if (**p == ',') { (*p)++; continue; }
        if (**p == '}') { (*p)++; return obj; }
        cJSON_Delete(obj);
        return NULL;
    }
    cJSON_Delete(obj);
    return NULL;
}

static cJSON *parse_array(const char **p)
{
    (*p)++; /* '[' */
    cJSON *arr = cJSON_CreateArray();
    skip_ws(p);
    if (**p == ']') { (*p)++; return arr; }
    while (**p) {
        skip_ws(p);
        cJSON *val = parse_value(p);
        if (!val) { cJSON_Delete(arr); return NULL; }
        cJSON_AddItemToArray(arr, val);
        skip_ws(p);
        if (**p == ',') { (*p)++; continue; }
        if (**p == ']') { (*p)++; return arr; }
        cJSON_Delete(arr);
        return NULL;
    }
    cJSON_Delete(arr);
    return NULL;
}

static cJSON *parse_value(const char **p)
{
    skip_ws(p);
    if (**p == '{') return parse_object(p);
    if (**p == '[') return parse_array(p);
    if (**p == '"') {
        char *s = parse_string_raw(p);
        if (!s) return NULL;
        cJSON *n = new_node(cJSON_String);
        n->valuestring = s;
        return n;
    }
    if (strncmp(*p, "true", 4) == 0)  { *p += 4; return cJSON_CreateBool(true); }
    if (strncmp(*p, "false", 5) == 0) { *p += 5; return cJSON_CreateBool(false); }
    if (strncmp(*p, "null", 4) == 0)  { *p += 4; return cJSON_CreateNull(); }
    if (**p == '-' || isdigit((unsigned char)**p)) {
        char *end = NULL;
        double d = strtod(*p, &end);
        if (end == *p) return NULL;
        *p = end;
        return cJSON_CreateNumber(d);
    }
    return NULL;
}

cJSON *cJSON_Parse(const char *value)
{
    if (!value) return NULL;
    const char *p = value;
    cJSON *root = parse_value(&p);
    skip_ws(&p);
    if (*p != '\0') {
        cJSON_Delete(root);
        return NULL;
    }
    return root;
}
