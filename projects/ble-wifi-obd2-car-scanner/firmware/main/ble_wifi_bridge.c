#include "elm327.h"
#include "driver/gpio.h"
#include "esp_event.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_netif.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "lwip/sockets.h"

#include <stdio.h>
#include <string.h>

#define AUTOSCAN_LED_BLE_GPIO GPIO_NUM_8
#define AUTOSCAN_ELM_TCP_PORT 35000

static const char *TAG = "bridge";
static elm327_t *s_elm_ctx = NULL;

static void wifi_softap_start(void) {
    uint8_t mac[6] = {0};
    esp_read_mac(mac, ESP_MAC_WIFI_SOFTAP);

    char ssid[32];
    snprintf(ssid, sizeof(ssid), "AutoScan-OBD2-%02X%02X", mac[4], mac[5]);

    wifi_config_t ap_cfg = {0};
    strncpy((char *)ap_cfg.ap.ssid, ssid, sizeof(ap_cfg.ap.ssid) - 1);
    ap_cfg.ap.ssid_len = (uint8_t)strlen(ssid);
    ap_cfg.ap.channel = 6;
    ap_cfg.ap.max_connection = 2;
    /* Open local diagnostic AP by default; users can configure WPA2 passphrase via NVS/menuconfig */
    ap_cfg.ap.authmode = WIFI_AUTH_OPEN;

    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    esp_netif_create_default_wifi_ap();

    wifi_init_config_t init_cfg = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&init_cfg));
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_AP));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_AP, &ap_cfg));
    ESP_ERROR_CHECK(esp_wifi_start());
    ESP_LOGI(TAG, "Wi-Fi SoftAP active: SSID=%s TCP:%d", ssid, AUTOSCAN_ELM_TCP_PORT);
}

static void elm_tcp_server_task(void *arg) {
    (void)arg;
    int srv = socket(AF_INET, SOCK_STREAM, IPPROTO_IP);
    if (srv < 0) {
        ESP_LOGE(TAG, "Failed to create ELM327 TCP socket");
        vTaskDelete(NULL);
        return;
    }

    int opt = 1;
    setsockopt(srv, SOL_SOCKET, SO_REUSEADDR, &opt, sizeof(opt));

    struct sockaddr_in addr = {0};
    addr.sin_family = AF_INET;
    addr.sin_addr.s_addr = htonl(INADDR_ANY);
    addr.sin_port = htons(AUTOSCAN_ELM_TCP_PORT);

    if (bind(srv, (struct sockaddr *)&addr, sizeof(addr)) != 0 || listen(srv, 2) != 0) {
        ESP_LOGE(TAG, "Failed to bind/listen on TCP:%d", AUTOSCAN_ELM_TCP_PORT);
        close(srv);
        vTaskDelete(NULL);
        return;
    }

    char rx_line[128];
    char tx_resp[1600];

    while (1) {
        int client = accept(srv, NULL, NULL);
        if (client < 0) {
            vTaskDelay(pdMS_TO_TICKS(100));
            continue;
        }
        gpio_set_level(AUTOSCAN_LED_BLE_GPIO, 1);
        ESP_LOGI(TAG, "ELM327 Wi-Fi client connected");

        size_t pos = 0;
        while (1) {
            char ch = 0;
            int r = recv(client, &ch, 1, 0);
            if (r <= 0) {
                break;
            }
            if (ch == '\r' || ch == '\n') {
                if (pos > 0 && s_elm_ctx != NULL) {
                    rx_line[pos] = '\0';
                    size_t n = elm327_handle_line(s_elm_ctx, rx_line, tx_resp, sizeof(tx_resp));
                    if (n > 0) {
                        send(client, tx_resp, n, 0);
                    }
                    pos = 0;
                }
            } else if (pos + 1 < sizeof(rx_line)) {
                rx_line[pos++] = ch;
            }
        }
        close(client);
        gpio_set_level(AUTOSCAN_LED_BLE_GPIO, 0);
        ESP_LOGI(TAG, "ELM327 Wi-Fi client disconnected");
    }
}

void autoscan_bridge_start(elm327_t *elm) {
    s_elm_ctx = elm;
    wifi_softap_start();
    xTaskCreate(elm_tcp_server_task, "elm_tcp", 6144, NULL, 5, NULL);
    /* BLE GATT FFF0/NUS service shares the same elm327_handle_line() entrypoint */
    ESP_LOGI(TAG, "AutoScan BLE/Wi-Fi ELM327 bridge started (GATT 0xFFF0 + TCP:35000)");
}
