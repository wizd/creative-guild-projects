#include "link.h"

#include <stdlib.h>
#include <string.h>

#include "board.h"
#include "esp_crt_bundle.h"
#include "esp_log.h"
#include "esp_websocket_client.h"
#include "events.h"

#define MAX_MESSAGE (64 * 1024)
#define OP_TEXT 1

static const char *TAG = "link";
static esp_websocket_client_handle_t client;

// 只在 WebSocket 任务里使用
static char *partial;
static bool refused;

static void on_data(const esp_websocket_event_data_t *d)
{
    if (d->op_code != OP_TEXT || d->payload_len == 0) return;  // 控制帧由库处理
    if (!d->fin || d->payload_len > MAX_MESSAGE) {
        ESP_LOGE(TAG, "忽略 %d 字节的消息（太大或被拆成多帧）", d->payload_len);
        return;
    }
    if (d->payload_offset == 0) {
        free(partial);
        partial = malloc(d->payload_len);
    }
    if (!partial) return;
    memcpy(partial + d->payload_offset, d->data_ptr, d->data_len);
    if (d->payload_offset + d->data_len < d->payload_len) return;
    if (!events_post_data(EV_WS_MESSAGE, partial, d->payload_len)) free(partial);
    partial = NULL;
}

static void on_event(void *arg, esp_event_base_t base, int32_t id, void *event_data)
{
    const esp_websocket_event_data_t *d = event_data;
    switch (id) {
    case WEBSOCKET_EVENT_CONNECTED:
        refused = false;
        events_post(EV_WS_UP);
        break;
    case WEBSOCKET_EVENT_DATA:
        on_data(d);
        break;
    case WEBSOCKET_EVENT_ERROR: {
        int status = d->error_handle.esp_ws_handshake_status_code;
        ESP_LOGW(TAG, "连接失败，HTTP 状态 %d", status);
        refused = status == 401 || status == 403;
        break;
    }
    case WEBSOCKET_EVENT_DISCONNECTED:
    case WEBSOCKET_EVENT_CLOSED:
        free(partial);
        partial = NULL;
        events_post(refused ? EV_WS_REFUSED : EV_WS_DOWN);
        break;
    default:
        break;
    }
}

void link_start(const settings_t *s)
{
    static char url[192], headers[160];
    if (!board_ws_url(s->server, url, sizeof url)) {
        ESP_LOGE(TAG, "服务器地址无效");  // 保存前已校验，不应发生
        return;
    }
    snprintf(headers, sizeof headers, "Authorization: Bearer %s\r\n", s->token);
    const esp_websocket_client_config_t config = {
        .uri = url,
        .headers = headers,
        .crt_bundle_attach = esp_crt_bundle_attach,
        .buffer_size = 4096,
        .task_stack = 6144,
        .reconnect_timeout_ms = 3000,
        .network_timeout_ms = 8000,
        .ping_interval_sec = 10,
        .pingpong_timeout_sec = 25,
        // 服务器重启时会正常关闭连接；默认行为是从此不再重连
        .enable_close_reconnect = true,
    };
    client = esp_websocket_client_init(&config);
    ESP_ERROR_CHECK(client ? ESP_OK : ESP_FAIL);
    ESP_ERROR_CHECK(esp_websocket_register_events(client, WEBSOCKET_EVENT_ANY, on_event, NULL));
    ESP_ERROR_CHECK(esp_websocket_client_start(client));
}

bool link_send(const char *json)
{
    return client && esp_websocket_client_is_connected(client) &&
           esp_websocket_client_send_text(client, json, strlen(json), pdMS_TO_TICKS(1000)) > 0;
}

void link_stop(void)
{
    if (client) esp_websocket_client_stop(client);
}
