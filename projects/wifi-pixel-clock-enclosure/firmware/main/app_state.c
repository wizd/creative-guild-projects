#include "app_state.h"

#include "custom_pattern.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "nvs.h"
#include "nvs_flash.h"
#include "sdkconfig.h"

#include <string.h>

static const char *TAG = "app_state";

#define NVS_NAMESPACE     "guild16"
#define NVS_KEY_CONFIG    "cfg_v1"
#define NVS_KEY_PATTERN   "pat_v1"
#define NVS_KEY_WIFI_SSID "wifi_ssid"
#define NVS_KEY_WIFI_PASS "wifi_pass"
#define NVS_KEY_BOOT_CNT  "boot_cnt"

static SemaphoreHandle_t s_mutex = NULL;
static clock_config_t s_cfg;
static clock_frame_t s_custom_pattern;
static clock_frame_t s_preview_frame;
static wifi_creds_t s_wifi_creds;
static runtime_status_t s_status;

static void lock_state(void)
{
    if (s_mutex) {
        xSemaphoreTake(s_mutex, portMAX_DELAY);
    }
}

static void unlock_state(void)
{
    if (s_mutex) {
        xSemaphoreGive(s_mutex);
    }
}

static void load_defaults(void)
{
    clock_config_init_default(&s_cfg);
#ifdef CONFIG_GUILD16_DEFAULT_BRIGHTNESS
    s_cfg.brightness = (uint8_t)CONFIG_GUILD16_DEFAULT_BRIGHTNESS;
#endif
#ifdef CONFIG_GUILD16_MAX_CURRENT_MA
    s_cfg.max_current_ma = (uint16_t)CONFIG_GUILD16_MAX_CURRENT_MA;
#endif
#ifdef CONFIG_GUILD16_DEFAULT_TZ
    strncpy(s_cfg.tz_posix, CONFIG_GUILD16_DEFAULT_TZ, sizeof(s_cfg.tz_posix) - 1u);
#endif
#ifdef CONFIG_GUILD16_DEFAULT_NTP
    strncpy(s_cfg.ntp_server, CONFIG_GUILD16_DEFAULT_NTP, sizeof(s_cfg.ntp_server) - 1u);
#endif
    clock_config_clamp(&s_cfg);
    custom_pattern_load_preset(&s_custom_pattern, PATTERN_PRESET_GUILD16);
    s_preview_frame = s_custom_pattern;
    memset(&s_wifi_creds, 0, sizeof(s_wifi_creds));
    memset(&s_status, 0, sizeof(s_status));
    strncpy(s_status.ip_addr, "0.0.0.0", sizeof(s_status.ip_addr) - 1u);
}

esp_err_t app_state_init(void)
{
    s_mutex = xSemaphoreCreateMutex();
    if (!s_mutex) {
        return ESP_ERR_NO_MEM;
    }

    load_defaults();

    nvs_handle_t nvs = 0;
    esp_err_t err = nvs_open(NVS_NAMESPACE, NVS_READONLY, &nvs);
    if (err == ESP_OK) {
        size_t sz = sizeof(s_cfg);
        if (nvs_get_blob(nvs, NVS_KEY_CONFIG, &s_cfg, &sz) == ESP_OK && sz == sizeof(s_cfg)) {
            clock_config_clamp(&s_cfg);
            ESP_LOGI(TAG, "Loaded saved config from NVS (mode=%u, br=%u, cap=%umA)",
                     (unsigned)s_cfg.mode, (unsigned)s_cfg.brightness, (unsigned)s_cfg.max_current_ma);
        }

        sz = sizeof(s_custom_pattern);
        if (nvs_get_blob(nvs, NVS_KEY_PATTERN, &s_custom_pattern, &sz) == ESP_OK &&
            sz == sizeof(s_custom_pattern)) {
            ESP_LOGI(TAG, "Loaded saved custom 16x16 pattern from NVS");
        }

        sz = sizeof(s_wifi_creds.ssid);
        if (nvs_get_str(nvs, NVS_KEY_WIFI_SSID, s_wifi_creds.ssid, &sz) == ESP_OK &&
            s_wifi_creds.ssid[0] != '\0') {
            s_wifi_creds.configured = true;
            sz = sizeof(s_wifi_creds.password);
            if (nvs_get_str(nvs, NVS_KEY_WIFI_PASS, s_wifi_creds.password, &sz) != ESP_OK) {
                s_wifi_creds.password[0] = '\0';
            }
            ESP_LOGI(TAG, "Loaded saved WiFi SSID: %s", s_wifi_creds.ssid);
        }
        nvs_close(nvs);
    } else if (err != ESP_ERR_NVS_NOT_FOUND) {
        ESP_LOGW(TAG, "NVS open read warning: %s", esp_err_to_name(err));
    }

    return ESP_OK;
}

void app_state_get_config(clock_config_t *out_cfg)
{
    if (!out_cfg) {
        return;
    }
    lock_state();
    *out_cfg = s_cfg;
    unlock_state();
}

esp_err_t app_state_set_config(const clock_config_t *cfg, bool persist_nvs)
{
    if (!cfg) {
        return ESP_ERR_INVALID_ARG;
    }
    clock_config_t clean = *cfg;
    clock_config_clamp(&clean);

    lock_state();
    s_cfg = clean;
    unlock_state();

    if (!persist_nvs) {
        return ESP_OK;
    }
    nvs_handle_t nvs = 0;
    esp_err_t err = nvs_open(NVS_NAMESPACE, NVS_READWRITE, &nvs);
    if (err != ESP_OK) {
        return err;
    }
    err = nvs_set_blob(nvs, NVS_KEY_CONFIG, &clean, sizeof(clean));
    if (err == ESP_OK) {
        err = nvs_commit(nvs);
    }
    nvs_close(nvs);
    return err;
}

void app_state_get_pattern(clock_frame_t *out_frame)
{
    if (!out_frame) {
        return;
    }
    lock_state();
    *out_frame = s_custom_pattern;
    unlock_state();
}

esp_err_t app_state_set_pattern(const clock_frame_t *frame, bool persist_nvs)
{
    if (!frame) {
        return ESP_ERR_INVALID_ARG;
    }
    lock_state();
    s_custom_pattern = *frame;
    unlock_state();

    if (!persist_nvs) {
        return ESP_OK;
    }
    nvs_handle_t nvs = 0;
    esp_err_t err = nvs_open(NVS_NAMESPACE, NVS_READWRITE, &nvs);
    if (err != ESP_OK) {
        return err;
    }
    err = nvs_set_blob(nvs, NVS_KEY_PATTERN, frame, sizeof(*frame));
    if (err == ESP_OK) {
        err = nvs_commit(nvs);
    }
    nvs_close(nvs);
    return err;
}

esp_err_t app_state_set_pattern_pixel(uint8_t x, uint8_t y, clock_rgb_t color, bool persist_nvs)
{
    if (x >= CLOCK_MATRIX_W || y >= CLOCK_MATRIX_H) {
        return ESP_ERR_INVALID_ARG;
    }
    clock_frame_t copy;
    lock_state();
    clock_frame_set(&s_custom_pattern, (int)x, (int)y, color);
    copy = s_custom_pattern;
    unlock_state();

    if (!persist_nvs) {
        return ESP_OK;
    }
    return app_state_set_pattern(&copy, true);
}

void app_state_update_preview(const clock_frame_t *logical_frame,
                              uint32_t raw_ma,
                              uint32_t estimated_ma,
                              bool power_capped)
{
    if (!logical_frame) {
        return;
    }
    lock_state();
    s_preview_frame = *logical_frame;
    s_status.raw_ma = raw_ma;
    s_status.estimated_ma = estimated_ma;
    s_status.power_capped = power_capped;
    unlock_state();
}

void app_state_get_preview(clock_frame_t *out_frame,
                           uint32_t *out_raw_ma,
                           uint32_t *out_estimated_ma,
                           bool *out_capped)
{
    lock_state();
    if (out_frame) *out_frame = s_preview_frame;
    if (out_raw_ma) *out_raw_ma = s_status.raw_ma;
    if (out_estimated_ma) *out_estimated_ma = s_status.estimated_ma;
    if (out_capped) *out_capped = s_status.power_capped;
    unlock_state();
}

void app_state_get_wifi_creds(wifi_creds_t *out_creds)
{
    if (!out_creds) {
        return;
    }
    lock_state();
    *out_creds = s_wifi_creds;
    unlock_state();
}

esp_err_t app_state_save_wifi_creds(const char *ssid, const char *password)
{
    if (!ssid || ssid[0] == '\0') {
        return ESP_ERR_INVALID_ARG;
    }
    wifi_creds_t creds;
    memset(&creds, 0, sizeof(creds));
    strncpy(creds.ssid, ssid, sizeof(creds.ssid) - 1u);
    if (password) {
        strncpy(creds.password, password, sizeof(creds.password) - 1u);
    }
    creds.configured = true;

    lock_state();
    s_wifi_creds = creds;
    unlock_state();

    nvs_handle_t nvs = 0;
    esp_err_t err = nvs_open(NVS_NAMESPACE, NVS_READWRITE, &nvs);
    if (err != ESP_OK) {
        return err;
    }
    err = nvs_set_str(nvs, NVS_KEY_WIFI_SSID, creds.ssid);
    if (err == ESP_OK) {
        err = nvs_set_str(nvs, NVS_KEY_WIFI_PASS, creds.password);
    }
    if (err == ESP_OK) {
        err = nvs_commit(nvs);
    }
    nvs_close(nvs);
    return err;
}

esp_err_t app_state_clear_wifi_creds(void)
{
    lock_state();
    memset(&s_wifi_creds, 0, sizeof(s_wifi_creds));
    unlock_state();

    nvs_handle_t nvs = 0;
    esp_err_t err = nvs_open(NVS_NAMESPACE, NVS_READWRITE, &nvs);
    if (err != ESP_OK) {
        return err;
    }
    (void)nvs_erase_key(nvs, NVS_KEY_WIFI_SSID);
    (void)nvs_erase_key(nvs, NVS_KEY_WIFI_PASS);
    err = nvs_commit(nvs);
    nvs_close(nvs);
    return err;
}

void app_state_get_status(runtime_status_t *out_status)
{
    if (!out_status) {
        return;
    }
    lock_state();
    *out_status = s_status;
    unlock_state();
}

void app_state_set_wifi_status(bool ap_mode, bool connected, int8_t rssi,
                               const char *ip, const char *ap_ssid)
{
    lock_state();
    s_status.wifi_ap_mode = ap_mode;
    s_status.wifi_connected = connected;
    s_status.wifi_rssi = rssi;
    if (ip) {
        strncpy(s_status.ip_addr, ip, sizeof(s_status.ip_addr) - 1u);
        s_status.ip_addr[sizeof(s_status.ip_addr) - 1u] = '\0';
    }
    if (ap_ssid) {
        strncpy(s_status.ap_ssid, ap_ssid, sizeof(s_status.ap_ssid) - 1u);
        s_status.ap_ssid[sizeof(s_status.ap_ssid) - 1u] = '\0';
    }
    unlock_state();
}

void app_state_set_ntp_synced(bool synced)
{
    lock_state();
    s_status.ntp_synced = synced;
    unlock_state();
}

void app_state_set_overlay(clock_overlay_t overlay, uint8_t ota_pct, bool ota_active)
{
    lock_state();
    s_status.overlay = overlay;
    s_status.ota_progress_pct = ota_pct;
    s_status.ota_in_progress = ota_active;
    unlock_state();
}

uint8_t app_state_bump_boot_counter(void)
{
    uint8_t cnt = 0u;
    nvs_handle_t nvs = 0;
    if (nvs_open(NVS_NAMESPACE, NVS_READWRITE, &nvs) == ESP_OK) {
        (void)nvs_get_u8(nvs, NVS_KEY_BOOT_CNT, &cnt);
        if (cnt < 250u) {
            cnt++;
        }
        (void)nvs_set_u8(nvs, NVS_KEY_BOOT_CNT, cnt);
        (void)nvs_commit(nvs);
        nvs_close(nvs);
    }
    return cnt;
}

void app_state_clear_boot_counter(void)
{
    nvs_handle_t nvs = 0;
    if (nvs_open(NVS_NAMESPACE, NVS_READWRITE, &nvs) == ESP_OK) {
        (void)nvs_set_u8(nvs, NVS_KEY_BOOT_CNT, 0u);
        (void)nvs_commit(nvs);
        nvs_close(nvs);
    }
}
