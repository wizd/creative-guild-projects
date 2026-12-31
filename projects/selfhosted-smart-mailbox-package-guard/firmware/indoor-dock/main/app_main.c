#include "board_pins.h"
#include "hub_bridge.h"
#include "mailguard_dock_fsm.h"
#include "mailguard_protocol.h"
#include "servo_led.h"

#include "esp_event.h"
#include "esp_log.h"
#include "esp_now.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#include "nvs_flash.h"
#include <string.h>

static const char *TAG = "mg_dock";
static QueueHandle_t s_evt_queue = NULL;
static mg_replay_guard_t s_replay = {0};

static void on_espnow_recv(const esp_now_recv_info_t *info, const uint8_t *data, int len) {
    if (!info || !data || len != (int)MG_FRAME_SIZE) return;
    mg_telemetry_t msg;
    if (!mg_protocol_unpack(data, &msg)) {
        ESP_LOGW(TAG, "Dropped invalid/corrupt ESP-NOW frame");
        return;
    }
    if (info->rx_ctrl) {
        msg.rssi_dbm = (int8_t)info->rx_ctrl->rssi;
    }
    if (!mg_replay_accept(&s_replay, msg.seq)) {
        ESP_LOGW(TAG, "Dropped replayed ESP-NOW seq=%lu", (unsigned long)msg.seq);
        return;
    }
    if (s_evt_queue) {
        xQueueSend(s_evt_queue, &msg, 0);
    }
}

static void init_radio_espnow(void) {
    esp_netif_init();
    esp_event_loop_create_default();
    esp_netif_create_default_wifi_sta();

    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    esp_wifi_init(&cfg);
    esp_wifi_set_mode(WIFI_MODE_STA);
    esp_wifi_start();

    if (strlen(CONFIG_MAILGUARD_WIFI_SSID) > 0) {
        wifi_config_t wcfg = {0};
        strncpy((char *)wcfg.sta.ssid, CONFIG_MAILGUARD_WIFI_SSID, sizeof(wcfg.sta.ssid) - 1);
        strncpy((char *)wcfg.sta.password, CONFIG_MAILGUARD_WIFI_PASS, sizeof(wcfg.sta.password) - 1);
        esp_wifi_set_config(WIFI_IF_STA, &wcfg);
        esp_wifi_connect();
    }

    esp_now_init();
    esp_now_register_recv_cb(on_espnow_recv);
}

void app_main(void) {
    nvs_flash_init();
    mg_servo_led_init();
    s_evt_queue = xQueueCreate(8, sizeof(mg_telemetry_t));
    init_radio_espnow();

    mg_dock_state_t dock;
    mg_dock_init(&dock);
    mg_servo_led_apply(&dock);

    ESP_LOGI(TAG, "MailGuard Indoor Dock ready (flag lowered -90 deg)");

    const uint32_t tick_ms = 20u;
    while (1) {
        mg_telemetry_t rx;
        while (xQueueReceive(s_evt_queue, &rx, 0) == pdTRUE) {
            ESP_LOGI(TAG, "RX evt=%s seq=%lu bat=%umV", mg_event_type_str(rx.event_type), (unsigned long)rx.seq, (unsigned)rx.battery_mv);
            mg_dock_on_event(&dock, &rx);
            mg_hub_bridge_forward_telemetry(CONFIG_MAILGUARD_PAIRED_DEVICE_ID, &rx);
        }

        mg_dock_action_t act = mg_dock_tick(&dock, tick_ms, mg_reset_button_is_pressed());
        mg_servo_led_apply(&dock);

        if (act == MG_DOCK_ACT_ACK_RESET) {
            ESP_LOGI(TAG, "Mechanical reset button pressed -> flag lowered & hub notified");
            mg_hub_bridge_send_ack(CONFIG_MAILGUARD_DOCK_ID, CONFIG_MAILGUARD_PAIRED_DEVICE_ID);
        } else if (act == MG_DOCK_ACT_SELF_TEST) {
            ESP_LOGI(TAG, "Long-press flag self-test triggered");
        }
        vTaskDelay(pdMS_TO_TICKS(tick_ms));
    }
}
