#include "nvs_store.h"

#include <string.h>
#include "esp_log.h"
#include "nvs.h"
#include "nvs_flash.h"
#include "sdkconfig.h"

static const char *TAG = "nvs_store";

#define NVS_NS_FEEDER       "feeder_cfg"
#define NVS_KEY_SETTINGS    "settings"
#define NVS_KEY_WIFI        "wifi"
#define NVS_KEY_SCHEDULES   "schedules"
#define NVS_KEY_LOGS        "logs"

#define STORE_MAGIC         0x47463236U /* "GF26" */
#define STORE_VERSION       1U

typedef struct {
    uint32_t          magic;
    uint16_t          version;
    uint16_t          reserved;
    feeder_settings_t cfg;
} settings_blob_t;

typedef struct {
    uint32_t        magic;
    uint16_t        version;
    uint16_t        count;
    feed_schedule_t list[FEEDER_MAX_SCHEDULES];
} schedules_blob_t;

void feeder_settings_default(feeder_settings_t *cfg)
{
    if (!cfg) {
        return;
    }
    memset(cfg, 0, sizeof(*cfg));
    cfg->closed_deg = CONFIG_FEEDER_SERVO_CLOSED_DEG;
    cfg->open_deg = CONFIG_FEEDER_SERVO_OPEN_DEG;
    cfg->portion_ms = CONFIG_FEEDER_PORTION_MS;
    cfg->grams_per_portion = CONFIG_FEEDER_GRAMS_PER_PORTION;
    cfg->default_portions = 1;
    cfg->anti_jam_enabled = true;
    cfg->buzzer_enabled = true;

    cfg->ir_mode = IR_MODE_DIGITAL;
    cfg->ir_low_active_high = true;
    cfg->ir_adc_threshold_mv = 1650;
    cfg->ir_adc_hysteresis_mv = 150;

    strncpy(cfg->timezone, CONFIG_FEEDER_DEFAULT_TZ, sizeof(cfg->timezone) - 1);
    cfg->api_token[0] = '\0';
}

void nvs_store_sanitize_settings(feeder_settings_t *cfg)
{
    if (!cfg) {
        return;
    }
    if (cfg->closed_deg > FEEDER_SERVO_MAX_DEG) {
        cfg->closed_deg = 0;
    }
    if (cfg->open_deg > FEEDER_SERVO_MAX_DEG) {
        cfg->open_deg = 80;
    }
    if (cfg->open_deg == cfg->closed_deg) {
        cfg->open_deg = (cfg->closed_deg <= 40) ? (uint16_t)(cfg->closed_deg + 80) : 0;
    }
    if (cfg->portion_ms < 150) {
        cfg->portion_ms = 150;
    } else if (cfg->portion_ms > 3000) {
        cfg->portion_ms = 3000;
    }
    if (cfg->grams_per_portion < 1) {
        cfg->grams_per_portion = 1;
    } else if (cfg->grams_per_portion > 100) {
        cfg->grams_per_portion = 100;
    }
    if (cfg->default_portions < FEEDER_MIN_PORTIONS) {
        cfg->default_portions = FEEDER_MIN_PORTIONS;
    } else if (cfg->default_portions > FEEDER_MAX_PORTIONS) {
        cfg->default_portions = FEEDER_MAX_PORTIONS;
    }
    if (cfg->ir_mode != IR_MODE_DIGITAL && cfg->ir_mode != IR_MODE_ANALOG) {
        cfg->ir_mode = IR_MODE_DIGITAL;
    }
    if (cfg->ir_adc_threshold_mv < 200) {
        cfg->ir_adc_threshold_mv = 200;
    } else if (cfg->ir_adc_threshold_mv > 3100) {
        cfg->ir_adc_threshold_mv = 3100;
    }
    if (cfg->ir_adc_hysteresis_mv > 600) {
        cfg->ir_adc_hysteresis_mv = 600;
    }
    cfg->timezone[sizeof(cfg->timezone) - 1] = '\0';
    if (cfg->timezone[0] == '\0') {
        strncpy(cfg->timezone, CONFIG_FEEDER_DEFAULT_TZ, sizeof(cfg->timezone) - 1);
    }
    cfg->api_token[sizeof(cfg->api_token) - 1] = '\0';
}

const char *feed_source_to_str(feed_source_t src)
{
    switch (src) {
    case FEED_SRC_SCHEDULE: return "schedule";
    case FEED_SRC_BUTTON:   return "button";
    case FEED_SRC_WEB:      return "web";
    case FEED_SRC_APP:      return "app";
    default:                return "unknown";
    }
}

feed_source_t feed_source_from_str(const char *str)
{
    if (!str) {
        return FEED_SRC_WEB;
    }
    if (strcmp(str, "schedule") == 0) return FEED_SRC_SCHEDULE;
    if (strcmp(str, "button") == 0)   return FEED_SRC_BUTTON;
    if (strcmp(str, "app") == 0)      return FEED_SRC_APP;
    if (strcmp(str, "web") == 0)      return FEED_SRC_WEB;
    return FEED_SRC_WEB;
}

const char *feed_result_to_str(feed_result_t res)
{
    switch (res) {
    case FEED_RES_OK:            return "ok";
    case FEED_RES_LOW_FOOD_WARN: return "low_food_warn";
    case FEED_RES_BUSY:          return "busy";
    case FEED_RES_ERROR:         return "error";
    default:                     return "error";
    }
}

const char *wifi_state_to_str(wifi_state_t st)
{
    switch (st) {
    case WIFI_STATE_AP_PORTAL:      return "ap_portal";
    case WIFI_STATE_STA_CONNECTING: return "sta_connecting";
    case WIFI_STATE_STA_CONNECTED:  return "sta_connected";
    default:                        return "idle";
    }
}

esp_err_t nvs_store_init(void)
{
    esp_err_t err = nvs_flash_init();
    if (err == ESP_ERR_NVS_NO_FREE_PAGES || err == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_LOGW(TAG, "NVS partition truncated or version mismatch, erasing...");
        ESP_ERROR_CHECK(nvs_flash_erase());
        err = nvs_flash_init();
    }
    return err;
}

esp_err_t nvs_store_load_settings(feeder_settings_t *out)
{
    if (!out) {
        return ESP_ERR_INVALID_ARG;
    }
    feeder_settings_default(out);

    nvs_handle_t handle;
    esp_err_t err = nvs_open(NVS_NS_FEEDER, NVS_READONLY, &handle);
    if (err != ESP_OK) {
        return ESP_OK; /* First boot: defaults apply */
    }

    settings_blob_t blob;
    size_t len = sizeof(blob);
    err = nvs_get_blob(handle, NVS_KEY_SETTINGS, &blob, &len);
    nvs_close(handle);

    if (err == ESP_OK && len == sizeof(blob) &&
        blob.magic == STORE_MAGIC && blob.version == STORE_VERSION) {
        *out = blob.cfg;
        nvs_store_sanitize_settings(out);
    }
    return ESP_OK;
}

esp_err_t nvs_store_save_settings(const feeder_settings_t *cfg)
{
    if (!cfg) {
        return ESP_ERR_INVALID_ARG;
    }
    settings_blob_t blob;
    memset(&blob, 0, sizeof(blob));
    blob.magic = STORE_MAGIC;
    blob.version = STORE_VERSION;
    blob.cfg = *cfg;
    nvs_store_sanitize_settings(&blob.cfg);

    nvs_handle_t handle;
    esp_err_t err = nvs_open(NVS_NS_FEEDER, NVS_READWRITE, &handle);
    if (err != ESP_OK) {
        return err;
    }
    err = nvs_set_blob(handle, NVS_KEY_SETTINGS, &blob, sizeof(blob));
    if (err == ESP_OK) {
        err = nvs_commit(handle);
    }
    nvs_close(handle);
    return err;
}

esp_err_t nvs_store_load_wifi(wifi_creds_t *out)
{
    if (!out) {
        return ESP_ERR_INVALID_ARG;
    }
    memset(out, 0, sizeof(*out));

    nvs_handle_t handle;
    esp_err_t err = nvs_open(NVS_NS_FEEDER, NVS_READONLY, &handle);
    if (err != ESP_OK) {
        return ESP_OK;
    }
    size_t len = sizeof(*out);
    err = nvs_get_blob(handle, NVS_KEY_WIFI, out, &len);
    nvs_close(handle);

    if (err != ESP_OK || len != sizeof(*out)) {
        memset(out, 0, sizeof(*out));
    } else {
        out->ssid[sizeof(out->ssid) - 1] = '\0';
        out->password[sizeof(out->password) - 1] = '\0';
        if (out->ssid[0] == '\0') {
            out->configured = false;
        }
    }
    return ESP_OK;
}

esp_err_t nvs_store_save_wifi(const wifi_creds_t *creds)
{
    if (!creds) {
        return ESP_ERR_INVALID_ARG;
    }
    nvs_handle_t handle;
    esp_err_t err = nvs_open(NVS_NS_FEEDER, NVS_READWRITE, &handle);
    if (err != ESP_OK) {
        return err;
    }
    err = nvs_set_blob(handle, NVS_KEY_WIFI, creds, sizeof(*creds));
    if (err == ESP_OK) {
        err = nvs_commit(handle);
    }
    nvs_close(handle);
    return err;
}

esp_err_t nvs_store_clear_wifi(void)
{
    nvs_handle_t handle;
    esp_err_t err = nvs_open(NVS_NS_FEEDER, NVS_READWRITE, &handle);
    if (err != ESP_OK) {
        return err;
    }
    err = nvs_erase_key(handle, NVS_KEY_WIFI);
    if (err == ESP_ERR_NVS_NOT_FOUND) {
        err = ESP_OK;
    }
    if (err == ESP_OK) {
        err = nvs_commit(handle);
    }
    nvs_close(handle);
    return err;
}

esp_err_t nvs_store_load_schedules(feed_schedule_t out[FEEDER_MAX_SCHEDULES], size_t *out_count)
{
    if (!out || !out_count) {
        return ESP_ERR_INVALID_ARG;
    }
    memset(out, 0, sizeof(feed_schedule_t) * FEEDER_MAX_SCHEDULES);
    *out_count = 0;

    nvs_handle_t handle;
    esp_err_t err = nvs_open(NVS_NS_FEEDER, NVS_READONLY, &handle);
    if (err != ESP_OK) {
        return ESP_OK;
    }
    schedules_blob_t blob;
    size_t len = sizeof(blob);
    err = nvs_get_blob(handle, NVS_KEY_SCHEDULES, &blob, &len);
    nvs_close(handle);

    if (err == ESP_OK && len == sizeof(blob) &&
        blob.magic == STORE_MAGIC && blob.version == STORE_VERSION) {
        size_t n = blob.count <= FEEDER_MAX_SCHEDULES ? blob.count : FEEDER_MAX_SCHEDULES;
        memcpy(out, blob.list, sizeof(feed_schedule_t) * n);
        *out_count = n;
    }
    return ESP_OK;
}

esp_err_t nvs_store_save_schedules(const feed_schedule_t list[FEEDER_MAX_SCHEDULES], size_t count)
{
    if (!list || count > FEEDER_MAX_SCHEDULES) {
        return ESP_ERR_INVALID_ARG;
    }
    schedules_blob_t blob;
    memset(&blob, 0, sizeof(blob));
    blob.magic = STORE_MAGIC;
    blob.version = STORE_VERSION;
    blob.count = (uint16_t)count;
    if (count > 0) {
        memcpy(blob.list, list, sizeof(feed_schedule_t) * count);
    }

    nvs_handle_t handle;
    esp_err_t err = nvs_open(NVS_NS_FEEDER, NVS_READWRITE, &handle);
    if (err != ESP_OK) {
        return err;
    }
    err = nvs_set_blob(handle, NVS_KEY_SCHEDULES, &blob, sizeof(blob));
    if (err == ESP_OK) {
        err = nvs_commit(handle);
    }
    nvs_close(handle);
    return err;
}

esp_err_t nvs_store_load_logs(feed_log_blob_t *out)
{
    if (!out) {
        return ESP_ERR_INVALID_ARG;
    }
    memset(out, 0, sizeof(*out));
    out->magic = STORE_MAGIC;
    out->version = STORE_VERSION;
    out->next_seq = 1;

    nvs_handle_t handle;
    esp_err_t err = nvs_open(NVS_NS_FEEDER, NVS_READONLY, &handle);
    if (err != ESP_OK) {
        return ESP_OK;
    }
    feed_log_blob_t tmp;
    size_t len = sizeof(tmp);
    err = nvs_get_blob(handle, NVS_KEY_LOGS, &tmp, &len);
    nvs_close(handle);

    if (err == ESP_OK && len == sizeof(tmp) &&
        tmp.magic == STORE_MAGIC && tmp.version == STORE_VERSION &&
        tmp.count <= FEEDER_MAX_LOGS && tmp.head < FEEDER_MAX_LOGS) {
        *out = tmp;
    }
    return ESP_OK;
}

esp_err_t nvs_store_save_logs(const feed_log_blob_t *blob)
{
    if (!blob) {
        return ESP_ERR_INVALID_ARG;
    }
    nvs_handle_t handle;
    esp_err_t err = nvs_open(NVS_NS_FEEDER, NVS_READWRITE, &handle);
    if (err != ESP_OK) {
        return err;
    }
    err = nvs_set_blob(handle, NVS_KEY_LOGS, blob, sizeof(*blob));
    if (err == ESP_OK) {
        err = nvs_commit(handle);
    }
    nvs_close(handle);
    return err;
}

esp_err_t nvs_store_clear_logs(void)
{
    nvs_handle_t handle;
    esp_err_t err = nvs_open(NVS_NS_FEEDER, NVS_READWRITE, &handle);
    if (err != ESP_OK) {
        return err;
    }
    err = nvs_erase_key(handle, NVS_KEY_LOGS);
    if (err == ESP_ERR_NVS_NOT_FOUND) {
        err = ESP_OK;
    }
    if (err == ESP_OK) {
        err = nvs_commit(handle);
    }
    nvs_close(handle);
    return err;
}
