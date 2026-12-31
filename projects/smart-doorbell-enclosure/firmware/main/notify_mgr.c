#include "notify_mgr.h"
#include "sd_storage.h"

#include "esp_crt_bundle.h"
#include "esp_http_client.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "nvs.h"
#include "sdkconfig.h"

#include <stdio.h>
#include <string.h>

static const char *TAG = "notify_mgr";

#define NOTIFY_NVS_NS "db_notify"

#ifndef CONFIG_DOORBELL_DEVICE_NAME
#define CONFIG_DOORBELL_DEVICE_NAME "Guild-Doorbell-27"
#endif

static SemaphoreHandle_t s_cfg_lock = NULL;
static QueueHandle_t     s_queue    = NULL;
static notify_config_t   s_cfg;

static void load_config_from_nvs(void)
{
    memset(&s_cfg, 0, sizeof(s_cfg));
    s_cfg.provider         = NOTIFY_PROVIDER_NONE;
    s_cfg.notify_on_button = true;
    s_cfg.notify_on_pir    = true;
    snprintf(s_cfg.device_name, sizeof(s_cfg.device_name), "%s", CONFIG_DOORBELL_DEVICE_NAME);

    nvs_handle_t h;
    if (nvs_open(NOTIFY_NVS_NS, NVS_READONLY, &h) != ESP_OK) {
        return;
    }
    uint8_t prov = 0;
    if (nvs_get_u8(h, "provider", &prov) == ESP_OK) {
        s_cfg.provider = (notify_provider_t)prov;
    }
    size_t len = sizeof(s_cfg.endpoint_url);
    (void)nvs_get_str(h, "url", s_cfg.endpoint_url, &len);
    len = sizeof(s_cfg.chat_id);
    (void)nvs_get_str(h, "chat_id", s_cfg.chat_id, &len);
    len = sizeof(s_cfg.auth_token);
    (void)nvs_get_str(h, "token", s_cfg.auth_token, &len);
    len = sizeof(s_cfg.device_name);
    (void)nvs_get_str(h, "dev_name", s_cfg.device_name, &len);
    uint8_t flags = 0x03;
    if (nvs_get_u8(h, "flags", &flags) == ESP_OK) {
        s_cfg.notify_on_button = (flags & 0x01U) != 0;
        s_cfg.notify_on_pir    = (flags & 0x02U) != 0;
    }
    nvs_close(h);
}

static bool dispatch_http_notification(const notify_config_t *cfg, const notify_event_t *evt)
{
    if (cfg->provider == NOTIFY_PROVIDER_NONE || cfg->endpoint_url[0] == '\0') {
        return false;
    }

    char body[768];
    const char *content_type = "application/json";
    int body_len = notify_build_payload(cfg, evt, body, sizeof(body), &content_type);
    if (body_len <= 0) {
        return false;
    }

    esp_http_client_config_t http_cfg = {
        .url               = cfg->endpoint_url,
        .method            = HTTP_METHOD_POST,
        .timeout_ms        = 6000,
        .crt_bundle_attach = esp_crt_bundle_attach,
    };

    esp_http_client_handle_t client = esp_http_client_init(&http_cfg);
    if (!client) {
        return false;
    }

    (void)esp_http_client_set_header(client, "Content-Type", content_type);
    if (cfg->auth_token[0] != '\0' &&
        (cfg->provider == NOTIFY_PROVIDER_WEBHOOK || cfg->provider == NOTIFY_PROVIDER_NTFY)) {
        char auth_hdr[160];
        snprintf(auth_hdr, sizeof(auth_hdr), "Bearer %s", cfg->auth_token);
        (void)esp_http_client_set_header(client, "Authorization", auth_hdr);
    }
    (void)esp_http_client_set_post_field(client, body, body_len);

    esp_err_t err = esp_http_client_perform(client);
    int status = esp_http_client_get_status_code(client);
    esp_http_client_cleanup(client);

    bool ok = (err == ESP_OK && status >= 200 && status < 300);
    if (ok) {
        ESP_LOGI(TAG, "Push delivered via %s (HTTP %d) for event %s",
                 notify_provider_str(cfg->provider), status, evt->event_id);
    } else {
        ESP_LOGW(TAG, "Push failed via %s (err=%s, HTTP %d)",
                 notify_provider_str(cfg->provider), esp_err_to_name(err), status);
    }
    return ok;
}

static void notify_worker_task(void *arg)
{
    (void)arg;
    notify_event_t evt;
    for (;;) {
        if (xQueueReceive(s_queue, &evt, portMAX_DELAY) == pdTRUE) {
            notify_config_t cfg_copy;
            notify_mgr_get_config(&cfg_copy, false);

            bool should_send = true;
            if (strcmp(evt.event_type, "button") == 0 && !cfg_copy.notify_on_button) {
                should_send = false;
            }
            if (strcmp(evt.event_type, "pir") == 0 && !cfg_copy.notify_on_pir) {
                should_send = false;
            }
            if (!should_send || cfg_copy.provider == NOTIFY_PROVIDER_NONE) {
                continue;
            }

            bool delivered = false;
            for (int attempt = 0; attempt < 3 && !delivered; ++attempt) {
                if (attempt > 0) {
                    vTaskDelay(pdMS_TO_TICKS(1500 * attempt));
                }
                delivered = dispatch_http_notification(&cfg_copy, &evt);
            }
            if (delivered) {
                (void)sd_storage_mark_notified(evt.event_id);
            }
        }
    }
}

esp_err_t notify_mgr_init(void)
{
    s_cfg_lock = xSemaphoreCreateMutex();
    s_queue    = xQueueCreate(8, sizeof(notify_event_t));
    if (!s_cfg_lock || !s_queue) {
        return ESP_ERR_NO_MEM;
    }
    load_config_from_nvs();
    xTaskCreatePinnedToCore(notify_worker_task, "notify_tx", 6144, NULL, 4, NULL, 0);
    return ESP_OK;
}

void notify_mgr_get_config(notify_config_t *out, bool mask_secret)
{
    if (!out) {
        return;
    }
    xSemaphoreTake(s_cfg_lock, portMAX_DELAY);
    *out = s_cfg;
    xSemaphoreGive(s_cfg_lock);
    if (mask_secret && out->auth_token[0] != '\0') {
        snprintf(out->auth_token, sizeof(out->auth_token), "********");
    }
}

esp_err_t notify_mgr_set_config(const notify_config_t *cfg)
{
    if (!cfg) {
        return ESP_ERR_INVALID_ARG;
    }
    xSemaphoreTake(s_cfg_lock, portMAX_DELAY);
    notify_config_t next = *cfg;
    /* Preserve existing token when UI submits masked placeholder */
    if (strcmp(next.auth_token, "********") == 0) {
        snprintf(next.auth_token, sizeof(next.auth_token), "%s", s_cfg.auth_token);
    }
    s_cfg = next;
    xSemaphoreGive(s_cfg_lock);

    nvs_handle_t h;
    esp_err_t err = nvs_open(NOTIFY_NVS_NS, NVS_READWRITE, &h);
    if (err != ESP_OK) {
        return err;
    }
    (void)nvs_set_u8(h, "provider", (uint8_t)next.provider);
    (void)nvs_set_str(h, "url", next.endpoint_url);
    (void)nvs_set_str(h, "chat_id", next.chat_id);
    (void)nvs_set_str(h, "token", next.auth_token);
    (void)nvs_set_str(h, "dev_name", next.device_name);
    uint8_t flags = (uint8_t)((next.notify_on_button ? 0x01U : 0U) |
                              (next.notify_on_pir    ? 0x02U : 0U));
    (void)nvs_set_u8(h, "flags", flags);
    err = nvs_commit(h);
    nvs_close(h);
    return err;
}

esp_err_t notify_mgr_enqueue(const visitor_record_t *record, const char *lan_ip)
{
    if (!s_queue || !record) {
        return ESP_ERR_INVALID_STATE;
    }
    notify_event_t evt;
    memset(&evt, 0, sizeof(evt));
    snprintf(evt.event_id, sizeof(evt.event_id), "%s", record->id);
    snprintf(evt.event_type, sizeof(evt.event_type), "%s", visitor_event_type_str(record->type));
    evt.timestamp_s = record->timestamp_s;
    evt.image_bytes = record->image_bytes;
    snprintf(evt.photo_url, sizeof(evt.photo_url),
             "http://%s/api/events/%s/photo",
             (lan_ip && lan_ip[0]) ? lan_ip : "doorbell.local",
             record->id);

    return (xQueueSend(s_queue, &evt, 0) == pdTRUE) ? ESP_OK : ESP_ERR_NO_MEM;
}
