#include "transport.h"

#include "esp_event.h"
#include "esp_http_client.h"
#include "esp_log.h"
#include "esp_now.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/event_groups.h"
#include "mqtt_client.h"
#include "nvs_flash.h"
#include <string.h>

static const char *TAG = "mg_tx";
static const uint8_t BROADCAST_MAC[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};

static bool send_espnow(const mg_telemetry_t *msg) {
    uint8_t frame[MG_FRAME_SIZE];
    if (!mg_protocol_pack(msg, frame)) return false;

    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    if (esp_wifi_init(&cfg) != ESP_OK) return false;
    esp_wifi_set_storage(WIFI_STORAGE_RAM);
    esp_wifi_set_mode(WIFI_MODE_STA);
    esp_wifi_start();

    if (esp_now_init() != ESP_OK) {
        esp_wifi_stop();
        return false;
    }

    esp_now_peer_info_t peer = {0};
    memcpy(peer.peer_addr, BROADCAST_MAC, 6);
    peer.channel = 0;
    peer.encrypt = false;
    esp_now_add_peer(&peer);

    esp_err_t err = esp_now_send(BROADCAST_MAC, frame, MG_FRAME_SIZE);
    vTaskDelay(pdMS_TO_TICKS(15));
    esp_now_deinit();
    esp_wifi_stop();
    ESP_LOGI(TAG, "ESP-NOW tx seq=%lu err=%d", (unsigned long)msg->seq, (int)err);
    return err == ESP_OK;
}

#if CONFIG_MAILGUARD_TRANSPORT_HTTP || CONFIG_MAILGUARD_TRANSPORT_MQTT
static bool send_http_json(const char *device_id, const mg_telemetry_t *msg) {
    char payload[320];
    if (mg_protocol_format_json(device_id, "http", msg, payload, sizeof(payload)) < 0) {
        return false;
    }
    esp_http_client_config_t http_cfg = {
        .url = CONFIG_MAILGUARD_HUB_URL,
        .method = HTTP_METHOD_POST,
        .timeout_ms = 3500,
    };
    esp_http_client_handle_t client = esp_http_client_init(&http_cfg);
    if (!client) return false;
    esp_http_client_set_header(client, "Content-Type", "application/json");
    esp_http_client_set_post_field(client, payload, (int)strlen(payload));
    esp_err_t err = esp_http_client_perform(client);
    int code = esp_http_client_get_status_code(client);
    esp_http_client_cleanup(client);
    ESP_LOGI(TAG, "HTTP POST status=%d err=%d", code, (int)err);
    return err == ESP_OK && code >= 200 && code < 300;
}
#endif

bool mg_transport_send(const char *device_id, const mg_telemetry_t *msg) {
    bool ok = false;
#if CONFIG_MAILGUARD_TRANSPORT_ESPNOW
    ok = send_espnow(msg) || ok;
#endif
#if CONFIG_MAILGUARD_TRANSPORT_HTTP
    ok = send_http_json(device_id, msg) || ok;
#endif
    (void)device_id;
    return ok;
}
