#include "http_client.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "board_config.h"
#include "cJSON.h"
#include "esp_crt_bundle.h"
#include "esp_http_client.h"
#include "esp_log.h"

static const char *TAG = "vc_http";

static void set_auth_header(esp_http_client_handle_t client) {
    char bearer[160];
    snprintf(bearer, sizeof(bearer), "Bearer %s", CONFIG_VC_DEVICE_TOKEN);
    esp_http_client_set_header(client, "Authorization", bearer);
}

esp_err_t vc_http_upload_voice_wav(const uint8_t *wav_buf, size_t wav_len, uint32_t *out_sleep_sec) {
    char url[256];
    snprintf(url, sizeof(url), "%s/api/devices/%s/voice", CONFIG_VC_SERVER_URL, CONFIG_VC_DEVICE_ID);

    esp_http_client_config_t cfg = {
        .url = url,
        .method = HTTP_METHOD_POST,
        .timeout_ms = 45000,
        .crt_bundle_attach = esp_crt_bundle_attach,
    };
    esp_http_client_handle_t client = esp_http_client_init(&cfg);
    if (!client) return ESP_FAIL;

    set_auth_header(client);
    esp_http_client_set_header(client, "Content-Type", "audio/wav");

    esp_err_t err = esp_http_client_open(client, (int)wav_len);
    if (err == ESP_OK) {
        int written = esp_http_client_write(client, (const char *)wav_buf, (int)wav_len);
        if (written < 0) err = ESP_FAIL;
    }
    if (err == ESP_OK) {
        esp_http_client_fetch_headers(client);
        int status = esp_http_client_get_status_code(client);
        char resp[512] = {0};
        esp_http_client_read_response(client, resp, sizeof(resp) - 1);
        ESP_LOGI(TAG, "POST /voice HTTP %d", status);
        if (status >= 200 && status < 300) {
            cJSON *root = cJSON_Parse(resp);
            if (root) {
                cJSON *sl = cJSON_GetObjectItem(root, "sleepSeconds");
                if (cJSON_IsNumber(sl) && out_sleep_sec) *out_sleep_sec = (uint32_t)sl->valueint;
                cJSON_Delete(root);
            }
        } else {
            err = ESP_FAIL;
        }
    }
    esp_http_client_close(client);
    esp_http_client_cleanup(client);
    return err;
}

esp_err_t vc_http_poll_next_frame(const char *current_etag, vc_poll_result_t *out_result) {
    char url[256];
    snprintf(url, sizeof(url), "%s/api/devices/%s/next-frame", CONFIG_VC_SERVER_URL, CONFIG_VC_DEVICE_ID);

    out_result->has_update = false;
    out_result->sleep_seconds = CONFIG_VC_DEFAULT_SLEEP_SEC;
    out_result->etag[0] = '\0';

    esp_http_client_config_t cfg = {
        .url = url,
        .method = HTTP_METHOD_GET,
        .timeout_ms = 15000,
        .crt_bundle_attach = esp_crt_bundle_attach,
    };
    esp_http_client_handle_t client = esp_http_client_init(&cfg);
    if (!client) return ESP_FAIL;

    set_auth_header(client);
    if (current_etag && current_etag[0] != '\0') {
        esp_http_client_set_header(client, "If-None-Match", current_etag);
    }

    esp_err_t err = esp_http_client_open(client, 0);
    if (err == ESP_OK) {
        esp_http_client_fetch_headers(client);
        int status = esp_http_client_get_status_code(client);
        if (status == 304) {
            ESP_LOGI(TAG, "Frame unchanged (HTTP 304) — skipping E-Ink refresh to save battery");
            out_result->has_update = false;
        } else if (status == 200) {
            char resp[1024] = {0};
            esp_http_client_read_response(client, resp, sizeof(resp) - 1);
            cJSON *root = cJSON_Parse(resp);
            if (root) {
                cJSON *sha = cJSON_GetObjectItem(root, "sha256");
                cJSON *sl = cJSON_GetObjectItem(root, "sleepSeconds");
                if (cJSON_IsString(sha)) {
                    snprintf(out_result->etag, sizeof(out_result->etag), "\"%s\"", sha->valuestring);
                }
                if (cJSON_IsNumber(sl)) {
                    out_result->sleep_seconds = (uint32_t)sl->valueint;
                }
                out_result->has_update = true;
                cJSON_Delete(root);
            }
        } else {
            ESP_LOGE(TAG, "GET /next-frame unexpected HTTP %d", status);
            err = ESP_FAIL;
        }
    }
    esp_http_client_close(client);
    esp_http_client_cleanup(client);
    return err;
}

esp_err_t vc_http_download_epd6(uint8_t *dst_buf, size_t dst_cap, size_t *out_len) {
    char url[256];
    snprintf(url, sizeof(url), "%s/api/devices/%s/next-frame.epd6", CONFIG_VC_SERVER_URL, CONFIG_VC_DEVICE_ID);

    esp_http_client_config_t cfg = {
        .url = url,
        .method = HTTP_METHOD_GET,
        .timeout_ms = 30000,
        .crt_bundle_attach = esp_crt_bundle_attach,
    };
    esp_http_client_handle_t client = esp_http_client_init(&cfg);
    if (!client) return ESP_FAIL;

    set_auth_header(client);
    esp_err_t err = esp_http_client_open(client, 0);
    size_t total = 0;
    if (err == ESP_OK) {
        esp_http_client_fetch_headers(client);
        int status = esp_http_client_get_status_code(client);
        if (status != 200) {
            err = ESP_FAIL;
        } else {
            while (total < dst_cap) {
                int r = esp_http_client_read(client, (char *)(dst_buf + total), (int)(dst_cap - total));
                if (r < 0) {
                    err = ESP_FAIL;
                    break;
                }
                if (r == 0) break;
                total += (size_t)r;
            }
        }
    }
    esp_http_client_close(client);
    esp_http_client_cleanup(client);
    if (out_len) *out_len = total;
    return err;
}

esp_err_t vc_http_post_telemetry(uint16_t battery_mv, uint8_t battery_pct, int rssi, const char *wake_reason) {
    char url[256];
    snprintf(url, sizeof(url), "%s/api/devices/%s/telemetry", CONFIG_VC_SERVER_URL, CONFIG_VC_DEVICE_ID);

    char body[256];
    snprintf(body, sizeof(body),
             "{\"batteryMv\":%u,\"batteryPct\":%u,\"rssi\":%d,\"wakeReason\":\"%s\",\"firmwareVersion\":\"%s\"}",
             (unsigned)battery_mv, (unsigned)battery_pct, rssi, wake_reason, VC_FIRMWARE_VERSION);

    esp_http_client_config_t cfg = {
        .url = url,
        .method = HTTP_METHOD_POST,
        .timeout_ms = 10000,
        .crt_bundle_attach = esp_crt_bundle_attach,
    };
    esp_http_client_handle_t client = esp_http_client_init(&cfg);
    if (!client) return ESP_FAIL;

    set_auth_header(client);
    esp_http_client_set_header(client, "Content-Type", "application/json");
    esp_http_client_set_post_field(client, body, (int)strlen(body));
    esp_err_t err = esp_http_client_perform(client);
    esp_http_client_cleanup(client);
    return err;
}
