#include "settings.h"
#include <stddef.h>
#include <string.h>
#include "bootloader_random.h"
#include "cJSON.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_random.h"
#include "esp_system.h"
#include "nvs.h"
#include "nvs_flash.h"

static const char *TAG = "settings";
#define NS "envmon"

settings_t settings;
char device_id[14];
char admin_code[9];

static bool wpa_ok(const char *s)
{
    size_t n = strlen(s);
    return n == 0 || (n >= 8 && n <= 63);
}
static bool any(const char *s) { (void)s; return true; }

typedef struct {
    const char *key; /* JSON name and NVS key (15 characters at most) */
    uint16_t off, size; /* size 0 = integer */
    int32_t lo, hi;
    bool secret;
    bool (*valid)(const char *);
    const char *def_s;
    int32_t def_i;
} field_t;

#define STR(k, check, def) {#k, offsetof(settings_t, k), sizeof(((settings_t *)0)->k), 0, 0, false, check, def, 0}
#define SEC(k, check) {#k, offsetof(settings_t, k), sizeof(((settings_t *)0)->k), 0, 0, true, check, "", 0}
#define INT(k, lo, hi, def) {#k, offsetof(settings_t, k), 0, lo, hi, false, NULL, NULL, def}
static const field_t fields[] = {
    STR(wifi_ssid, any, ""),
    SEC(wifi_pass, wpa_ok),
    STR(hostname, valid_hostname, "envmon"),
    STR(mqtt_uri, valid_mqtt_uri, ""),
    STR(mqtt_user, any, ""),
    SEC(mqtt_pass, any),
    STR(mqtt_topic, valid_topic, NULL), /* default: envmon/<id> */
    INT(mqtt_interval, 2, 3600, 30),
    INT(ha_discovery, 0, 1, 1),
    INT(influx, 0, 1, 0),
    INT(aqi_us, 0, 1, 0),
    INT(pm_period, 0, 60, 0),
    INT(temp_offset, -100, 100, 0),
    INT(oled_off, 0, 240, 10),
};
#define N_FIELDS (sizeof fields / sizeof *fields)

static char *sp(settings_t *s, const field_t *f) { return (char *)s + f->off; }
static int32_t *ip(settings_t *s, const field_t *f) { return (int32_t *)(void *)((char *)s + f->off); }

static void make_admin_code(void)
{
    static const char abc[] = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"; /* no 0/O, 1/I/L */
    bootloader_random_enable(); /* the RNG has no entropy source before Wi-Fi starts */
    for (int i = 0; i < 8; i++) admin_code[i] = abc[esp_random() % (sizeof abc - 1)];
    bootloader_random_disable();
    admin_code[8] = 0;
}

void settings_load(void)
{
    esp_err_t e = nvs_flash_init();
    if (e == ESP_ERR_NVS_NO_FREE_PAGES || e == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        e = nvs_flash_init();
    }
    ESP_ERROR_CHECK(e);

    uint8_t mac[6];
    ESP_ERROR_CHECK(esp_read_mac(mac, ESP_MAC_WIFI_STA));
    sbuf_t b;
    sb_init(&b, device_id, sizeof device_id);
    sb_printf(&b, "envmon-%02x%02x%02x", mac[3], mac[4], mac[5]);

    nvs_handle_t h;
    ESP_ERROR_CHECK(nvs_open(NS, NVS_READWRITE, &h));
    for (size_t i = 0; i < N_FIELDS; i++) {
        const field_t *f = &fields[i];
        if (f->size) {
            size_t n = f->size;
            if (nvs_get_str(h, f->key, sp(&settings, f), &n) == ESP_OK && f->valid(sp(&settings, f))) continue;
            if (f->def_s) strlcpy(sp(&settings, f), f->def_s, f->size);
            else {
                sb_init(&b, sp(&settings, f), f->size);
                sb_printf(&b, "envmon/%s", device_id + 7);
            }
        } else {
            int32_t v;
            bool ok = nvs_get_i32(h, f->key, &v) == ESP_OK && v >= f->lo && v <= f->hi;
            *ip(&settings, f) = ok ? v : f->def_i;
        }
    }
    size_t n = sizeof admin_code;
    if (nvs_get_str(h, "admin_code", admin_code, &n) != ESP_OK || strlen(admin_code) != 8) {
        make_admin_code();
        ESP_ERROR_CHECK(nvs_set_str(h, "admin_code", admin_code));
        ESP_ERROR_CHECK(nvs_commit(h));
    }
    nvs_close(h);
    ESP_LOGI(TAG, "%s, admin code %s", device_id, admin_code); /* local serial port only */
}

void settings_factory_reset(void)
{
    ESP_LOGW(TAG, "factory reset");
    nvs_handle_t h;
    if (nvs_open(NS, NVS_READWRITE, &h) == ESP_OK) {
        nvs_erase_all(h);
        nvs_commit(h);
        nvs_close(h);
    }
    esp_restart();
}

void settings_to_json(sbuf_t *b)
{
    for (size_t i = 0; i < N_FIELDS; i++) {
        const field_t *f = &fields[i];
        sb_printf(b, i ? "," : "{");
        if (f->secret) sb_printf(b, "\"%s_set\":%s", f->key, *sp(&settings, f) ? "true" : "false");
        else if (f->size) {
            sb_printf(b, "\"%s\":", f->key);
            sb_json_str(b, sp(&settings, f));
        } else sb_printf(b, "\"%s\":%ld", f->key, (long)*ip(&settings, f));
    }
    sb_printf(b, "}");
}

static const char *store(settings_t *s)
{
    nvs_handle_t h;
    if (nvs_open(NS, NVS_READWRITE, &h) != ESP_OK) return "storage unavailable";
    esp_err_t e = ESP_OK;
    for (size_t i = 0; i < N_FIELDS && e == ESP_OK; i++) {
        const field_t *f = &fields[i];
        e = f->size ? nvs_set_str(h, f->key, sp(s, f)) : nvs_set_i32(h, f->key, *ip(s, f));
    }
    if (e == ESP_OK) e = nvs_commit(h);
    nvs_close(h);
    return e == ESP_OK ? NULL : "storage write failed";
}

const char *settings_from_json(const char *json)
{
    static char err[64];
    cJSON *root = cJSON_Parse(json);
    if (!cJSON_IsObject(root)) {
        cJSON_Delete(root);
        return "invalid JSON";
    }
    settings_t *n = malloc(sizeof *n);
    if (!n) {
        cJSON_Delete(root);
        return "out of memory";
    }
    *n = settings;
    err[0] = 0;
    for (size_t i = 0; i < N_FIELDS && !err[0]; i++) {
        const field_t *f = &fields[i];
        const cJSON *v = cJSON_GetObjectItemCaseSensitive(root, f->key);
        if (!v) continue; /* absent = keep */
        bool ok;
        if (f->size) {
            ok = cJSON_IsString(v) && strlen(v->valuestring) < f->size && f->valid(v->valuestring);
            if (ok) strlcpy(sp(n, f), v->valuestring, f->size);
        } else {
            double d = cJSON_IsBool(v) ? cJSON_IsTrue(v) : v->valuedouble;
            ok = (cJSON_IsNumber(v) || cJSON_IsBool(v)) && d >= f->lo && d <= f->hi && d == (int32_t)d;
            if (ok) *ip(n, f) = (int32_t)d;
        }
        if (!ok) snprintf(err, sizeof err, "invalid value: %s", f->key);
    }
    cJSON_Delete(root);
    const char *r = err[0] ? err : store(n);
    free(n);
    return r;
}
