#include "ota_service.h"

#include "app_state.h"
#include "esp_app_desc.h"
#include "esp_http_client.h"
#include "esp_https_ota.h"
#include "esp_log.h"
#include "esp_ota_ops.h"
#include "esp_partition.h"
#include "esp_system.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const char *TAG = "ota_svc";

#define OTA_BUF_SIZE      4096u
#define OTA_MIN_SIZE      65536u
#define OTA_URL_MAX_LEN   256u
#define ESP_IMAGE_MAGIC   0xE9u

void ota_service_mark_app_valid(void)
{
    const esp_partition_t *running = esp_ota_get_running_partition();
    esp_ota_img_states_t state = ESP_OTA_IMG_UNDEFINED;
    if (running && esp_ota_get_state_partition(running, &state) == ESP_OK) {
        if (state == ESP_OTA_IMG_PENDING_VERIFY) {
            ESP_LOGI(TAG, "Marking OTA slot '%s' valid (rollback cancelled)", running->label);
            (void)esp_ota_mark_app_valid_cancel_rollback();
        }
    }
}

void ota_service_get_info(char *slot_out, size_t slot_cap, char *ver_out, size_t ver_cap)
{
    const esp_partition_t *running = esp_ota_get_running_partition();
    const esp_app_desc_t *desc = esp_app_get_description();

    if (slot_out && slot_cap > 0u) {
        strncpy(slot_out, running ? running->label : "unknown", slot_cap - 1u);
        slot_out[slot_cap - 1u] = '\0';
    }
    if (ver_out && ver_cap > 0u) {
        strncpy(ver_out, desc ? desc->version : "1.0.0", ver_cap - 1u);
        ver_out[ver_cap - 1u] = '\0';
    }
}

static void ota_reboot_task(void *arg)
{
    (void)arg;
    vTaskDelay(pdMS_TO_TICKS(1200));
    esp_restart();
}

esp_err_t ota_service_handle_upload(httpd_req_t *req)
{
    size_t total_len = req->content_len;
    if (total_len < OTA_MIN_SIZE) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Firmware image too small");
        return ESP_FAIL;
    }

    const esp_partition_t *update_part = esp_ota_get_next_update_partition(NULL);
    if (!update_part) {
        httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "No OTA partition available");
        return ESP_FAIL;
    }
    if (total_len > update_part->size) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Firmware exceeds OTA partition size");
        return ESP_FAIL;
    }

    uint8_t *buf = malloc(OTA_BUF_SIZE);
    if (!buf) {
        httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "Out of memory");
        return ESP_ERR_NO_MEM;
    }

    esp_ota_handle_t ota_handle = 0;
    esp_err_t err = esp_ota_begin(update_part, total_len, &ota_handle);
    if (err != ESP_OK) {
        free(buf);
        ESP_LOGE(TAG, "esp_ota_begin failed: %s", esp_err_to_name(err));
        httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "OTA begin failed");
        return err;
    }

    app_state_set_overlay(CLOCK_OVERLAY_OTA_PROGRESS, 0u, true);
    ESP_LOGI(TAG, "Starting binary OTA upload (%u bytes -> %s)",
             (unsigned)total_len, update_part->label);

    size_t received = 0u;
    bool checked_magic = false;

    while (received < total_len) {
        size_t want = total_len - received;
        if (want > OTA_BUF_SIZE) {
            want = OTA_BUF_SIZE;
        }
        int r = httpd_req_recv(req, (char *)buf, want);
        if (r == HTTPD_SOCK_ERR_TIMEOUT) {
            continue;
        }
        if (r <= 0) {
            ESP_LOGE(TAG, "OTA recv aborted at %u/%u bytes", (unsigned)received, (unsigned)total_len);
            err = ESP_FAIL;
            break;
        }

        if (!checked_magic) {
            checked_magic = true;
            if (buf[0] != ESP_IMAGE_MAGIC) {
                ESP_LOGE(TAG, "Invalid ESP32 firmware magic: 0x%02X", (unsigned)buf[0]);
                err = ESP_ERR_INVALID_ARG;
                break;
            }
        }

        err = esp_ota_write(ota_handle, buf, (size_t)r);
        if (err != ESP_OK) {
            ESP_LOGE(TAG, "esp_ota_write failed: %s", esp_err_to_name(err));
            break;
        }

        received += (size_t)r;
        uint8_t pct = (uint8_t)((received * 100u) / total_len);
        app_state_set_overlay(CLOCK_OVERLAY_OTA_PROGRESS, pct, true);
    }

    free(buf);

    if (err != ESP_OK) {
        (void)esp_ota_abort(ota_handle);
        app_state_set_overlay(CLOCK_OVERLAY_NONE, 0u, false);
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "OTA upload failed");
        return err;
    }

    err = esp_ota_end(ota_handle);
    if (err != ESP_OK) {
        app_state_set_overlay(CLOCK_OVERLAY_NONE, 0u, false);
        ESP_LOGE(TAG, "esp_ota_end validation failed: %s", esp_err_to_name(err));
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Firmware image verification failed");
        return err;
    }

    err = esp_ota_set_boot_partition(update_part);
    if (err != ESP_OK) {
        app_state_set_overlay(CLOCK_OVERLAY_NONE, 0u, false);
        ESP_LOGE(TAG, "esp_ota_set_boot_partition failed: %s", esp_err_to_name(err));
        httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "Set boot partition failed");
        return err;
    }

    app_state_set_overlay(CLOCK_OVERLAY_OTA_PROGRESS, 100u, true);
    ESP_LOGI(TAG, "OTA update succeeded! Booting '%s'...", update_part->label);

    httpd_resp_set_type(req, "application/json");
    httpd_resp_sendstr(req, "{\"ok\":true,\"rebooting\":true}");
    xTaskCreate(ota_reboot_task, "ota_reboot", 2048, NULL, 5, NULL);
    return ESP_OK;
}

static void url_ota_task(void *arg)
{
    char *url = (char *)arg;
    app_state_set_overlay(CLOCK_OVERLAY_OTA_PROGRESS, 10u, true);

    esp_http_client_config_t http_cfg = {
        .url = url,
        .timeout_ms = 15000,
        .keep_alive_enable = true,
    };
    esp_https_ota_config_t ota_cfg = {
        .http_config = &http_cfg,
    };

    ESP_LOGI(TAG, "Starting URL OTA from %s", url);
    esp_err_t ret = esp_https_ota(&ota_cfg);
    free(url);

    if (ret == ESP_OK) {
        app_state_set_overlay(CLOCK_OVERLAY_OTA_PROGRESS, 100u, true);
        ESP_LOGI(TAG, "URL OTA succeeded, restarting...");
        vTaskDelay(pdMS_TO_TICKS(1000));
        esp_restart();
    } else {
        ESP_LOGE(TAG, "URL OTA failed: %s", esp_err_to_name(ret));
        app_state_set_overlay(CLOCK_OVERLAY_NONE, 0u, false);
    }
    vTaskDelete(NULL);
}

esp_err_t ota_service_start_url_update(const char *url)
{
    if (!url || (strncmp(url, "http://", 7) != 0 && strncmp(url, "https://", 8) != 0)) {
        return ESP_ERR_INVALID_ARG;
    }
    size_t len = strlen(url);
    if (len >= OTA_URL_MAX_LEN) {
        return ESP_ERR_INVALID_ARG;
    }
    char *copy = malloc(len + 1u);
    if (!copy) {
        return ESP_ERR_NO_MEM;
    }
    memcpy(copy, url, len + 1u);
    if (xTaskCreate(url_ota_task, "url_ota", 8192, copy, 5, NULL) != pdPASS) {
        free(copy);
        return ESP_ERR_NO_MEM;
    }
    return ESP_OK;
}
