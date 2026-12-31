#include "app_config.h"
#include "aquarium_ctrl.h"
#include "aquarium_hal.h"
#include "web_server.h"
#include "wifi_ntp.h"

#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs.h"
#include "nvs_flash.h"

#include <string.h>

static const char *TAG = "aqua_main";

static aqua_engine_t s_engine;
static aqua_api_ctx_t s_api_ctx;

#define NVS_CFG_KEY "cfg_blob"

static void load_config_from_nvs(aqua_config_t *cfg)
{
    nvs_handle_t nvs = 0;
    if (nvs_open(AQUA_NVS_NAMESPACE, NVS_READONLY, &nvs) != ESP_OK) {
        return;
    }
    size_t len = sizeof(*cfg);
    aqua_config_t tmp;
    if (nvs_get_blob(nvs, NVS_CFG_KEY, &tmp, &len) == ESP_OK && len == sizeof(*cfg)) {
        *cfg = tmp;
        ESP_LOGI(TAG, "Loaded persisted controller config from NVS");
    }
    nvs_close(nvs);
}

static void save_config_to_nvs(const aqua_config_t *cfg)
{
    nvs_handle_t nvs = 0;
    if (nvs_open(AQUA_NVS_NAMESPACE, NVS_READWRITE, &nvs) != ESP_OK) {
        return;
    }
    nvs_set_blob(nvs, NVS_CFG_KEY, cfg, sizeof(*cfg));
    nvs_commit(nvs);
    nvs_close(nvs);
    ESP_LOGI(TAG, "Saved controller config to NVS");
}

static void control_loop_task(void *arg)
{
    (void)arg;
    uint32_t btn_hold_ticks = 0;
    bool btn_was_pressed = false;

    while (1) {
        uint64_t now_ms = aqua_hal_uptime_ms();
        uint64_t epoch_s = 0;
        int32_t day_key = 0;
        uint16_t min_of_day = 0;
        bool time_valid = aqua_wifi_get_localtime(&epoch_s, &day_key, &min_of_day);

        aqua_wifi_ntp_poll(&s_engine.net);
        aqua_engine_step(&s_engine, now_ms, epoch_s, day_key, min_of_day, time_valid);

        /* Handle SW3 user button: short press = manual feed, 5s hold = WiFi AP reset */
        bool pressed = aqua_hal_read_user_button();
        if (pressed) {
            btn_hold_ticks++;
            if (btn_hold_ticks == 25U) { /* 25 * 200ms = 5s */
                ESP_LOGW(TAG, "User button 5s hold -> resetting WiFi provisioning");
                (void)aqua_wifi_reset_provisioning();
            }
        } else {
            if (btn_was_pressed && btn_hold_ticks >= 1U && btn_hold_ticks < 15U) {
                ESP_LOGI(TAG, "User button short press -> manual feed");
                aqua_engine_manual_feed(&s_engine, 1U, now_ms, epoch_s);
            }
            btn_hold_ticks = 0;
        }
        btn_was_pressed = pressed;

        vTaskDelay(pdMS_TO_TICKS(200));
    }
}

void app_main(void)
{
    esp_err_t nvs_err = nvs_flash_init();
    if (nvs_err == ESP_ERR_NVS_NO_FREE_PAGES || nvs_err == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        nvs_err = nvs_flash_init();
    }
    ESP_ERROR_CHECK(nvs_err);

    ESP_LOGI(TAG, "Maker Guild #31 Aquarium Controller v%s (%s)",
             AQUA_FW_VERSION, AQUA_HW_REV);

    if (aqua_hal_init() != AQUA_OK) {
        ESP_LOGE(TAG, "HAL init failed!");
        return;
    }

    aqua_engine_init(&s_engine);
    load_config_from_nvs(&s_engine.cfg);
    s_engine.ph_sensor.cal = s_engine.cfg.ph_cal;

    (void)aqua_wifi_ntp_init(&s_engine.net);

    s_api_ctx.engine = &s_engine;
    s_api_ctx.on_wifi_save = aqua_wifi_save_credentials;
    s_api_ctx.on_config_saved = save_config_to_nvs;

#ifndef CONFIG_AQUA_HTTP_PORT
#define CONFIG_AQUA_HTTP_PORT 80
#endif
    (void)aqua_web_server_start(&s_api_ctx, (uint16_t)CONFIG_AQUA_HTTP_PORT);

    xTaskCreate(control_loop_task, "aqua_ctrl", 6144, NULL, 5, NULL);
}
