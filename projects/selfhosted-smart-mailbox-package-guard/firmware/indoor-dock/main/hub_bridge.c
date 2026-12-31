#include "hub_bridge.h"

#include "esp_http_client.h"
#include "esp_log.h"
#include <stdio.h>
#include <string.h>

static const char *TAG = "mg_bridge";

static bool post_json(const char *path, const char *json_body) {
    char url[256];
    int n = snprintf(url, sizeof(url), "%s%s", CONFIG_MAILGUARD_HUB_BASE_URL, path);
    if (n < 0 || (size_t)n >= sizeof(url)) return false;

    esp_http_client_config_t cfg = {
        .url = url,
        .method = HTTP_METHOD_POST,
        .timeout_ms = 3000,
    };
    esp_http_client_handle_t client = esp_http_client_init(&cfg);
    if (!client) return false;

    esp_http_client_set_header(client, "Content-Type", "application/json");
    esp_http_client_set_post_field(client, json_body, (int)strlen(json_body));
    esp_err_t err = esp_http_client_perform(client);
    int status = esp_http_client_get_status_code(client);
    esp_http_client_cleanup(client);
    ESP_LOGI(TAG, "POST %s -> status=%d err=%d", path, status, (int)err);
    return err == ESP_OK && status >= 200 && status < 300;
}

bool mg_hub_bridge_forward_telemetry(const char *device_id, const mg_telemetry_t *msg) {
    char payload[320];
    if (mg_protocol_format_json(device_id, "espnow-bridge", msg, payload, sizeof(payload)) < 0) {
        return false;
    }
    return post_json("/api/v1/events/ingest", payload);
}

bool mg_hub_bridge_send_ack(const char *dock_id, const char *device_id) {
    char payload[192];
    int n = snprintf(
        payload,
        sizeof(payload),
        "{\"dock_id\":\"%s\",\"device_id\":\"%s\",\"action\":\"RESET_FLAG\"}",
        dock_id,
        device_id
    );
    if (n < 0 || (size_t)n >= sizeof(payload)) return false;
    return post_json("/api/v1/dock/ack", payload);
}
