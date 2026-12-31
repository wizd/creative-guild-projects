#ifndef GUILD16_APP_STATE_H
#define GUILD16_APP_STATE_H

#include "clock_types.h"
#include "esp_err.h"

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define WIFI_SSID_MAX_LEN 33u
#define WIFI_PASS_MAX_LEN 65u

typedef struct {
    char ssid[WIFI_SSID_MAX_LEN];
    char password[WIFI_PASS_MAX_LEN];
    bool configured;
} wifi_creds_t;

typedef struct {
    bool wifi_ap_mode;
    bool wifi_connected;
    bool ntp_synced;
    int8_t wifi_rssi;
    char ip_addr[16];
    char ap_ssid[33];
    uint32_t estimated_ma;
    uint32_t raw_ma;
    bool power_capped;
    clock_overlay_t overlay;
    uint8_t ota_progress_pct;
    bool ota_in_progress;
} runtime_status_t;

esp_err_t app_state_init(void);

/* Thread-safe configuration access & NVS persistence */
void app_state_get_config(clock_config_t *out_cfg);
esp_err_t app_state_set_config(const clock_config_t *cfg, bool persist_nvs);

/* Thread-safe custom 16x16 pattern access & NVS persistence */
void app_state_get_pattern(clock_frame_t *out_frame);
esp_err_t app_state_set_pattern(const clock_frame_t *frame, bool persist_nvs);
esp_err_t app_state_set_pattern_pixel(uint8_t x, uint8_t y, clock_rgb_t color, bool persist_nvs);

/* Latest rendered frame snapshot for Web Control Panel live preview */
void app_state_update_preview(const clock_frame_t *logical_frame,
                              uint32_t raw_ma,
                              uint32_t estimated_ma,
                              bool power_capped);
void app_state_get_preview(clock_frame_t *out_frame,
                           uint32_t *out_raw_ma,
                           uint32_t *out_estimated_ma,
                           bool *out_capped);

/* WiFi credentials in NVS */
void app_state_get_wifi_creds(wifi_creds_t *out_creds);
esp_err_t app_state_save_wifi_creds(const char *ssid, const char *password);
esp_err_t app_state_clear_wifi_creds(void);

/* Runtime status accessors */
void app_state_get_status(runtime_status_t *out_status);
void app_state_set_wifi_status(bool ap_mode, bool connected, int8_t rssi,
                               const char *ip, const char *ap_ssid);
void app_state_set_ntp_synced(bool synced);
void app_state_set_overlay(clock_overlay_t overlay, uint8_t ota_pct, bool ota_active);

/* Rapid power-cycle boot counter (3x power cycle within 5s -> force AP provisioning) */
uint8_t app_state_bump_boot_counter(void);
void app_state_clear_boot_counter(void);

#ifdef __cplusplus
}
#endif

#endif /* GUILD16_APP_STATE_H */
