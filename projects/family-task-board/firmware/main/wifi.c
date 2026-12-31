#include <string.h>

#include "bootloader_random.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_random.h"
#include "esp_wifi.h"
#include "events.h"
#include "platform.h"

static const char *TAG = "wifi";
static bool stopping;

static void on_event(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
        events_post(EV_NET_UP);
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_START) {
        esp_wifi_connect();
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED && !stopping) {
        const wifi_event_sta_disconnected_t *e = data;
        ESP_LOGW(TAG, "断开，原因 %d，重试", e->reason);
        events_post(EV_NET_DOWN);
        esp_wifi_connect();  // 每次都要先扫描几秒，不会空转
    }
}

static void init(void)
{
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    const wifi_init_config_t config = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&config));
    // 配置由 settings.c 管，不让 WiFi 库另存一份密码
    ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));
    ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, on_event, NULL));
    ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, on_event, NULL));
}

void platform_net_start(const settings_t *s)
{
    init();
    esp_netif_create_default_wifi_sta();
    wifi_config_t config = {
        .sta.threshold.authmode = s->password[0] ? WIFI_AUTH_WPA_PSK : WIFI_AUTH_OPEN,
        .sta.scan_method = WIFI_ALL_CHANNEL_SCAN,  // 多个同名路由器时选信号最好的
    };
    // 这两个字段允许不带结尾的 0
    memcpy(config.sta.ssid, s->ssid, strnlen(s->ssid, sizeof config.sta.ssid));
    memcpy(config.sta.password, s->password, strnlen(s->password, sizeof config.sta.password));
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA, &config));
    ESP_ERROR_CHECK(esp_wifi_start());
}

void platform_net_start_setup(char ssid[33], char password[65], char url[64])
{
    init();
    esp_netif_create_default_wifi_ap();
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_AP));

    uint8_t mac[6];
    ESP_ERROR_CHECK(esp_read_mac(mac, ESP_MAC_WIFI_SOFTAP));
    snprintf(ssid, 33, "FamilyBoard-%02X%02X", mac[4], mac[5]);
    // 去掉了 0/o、1/l/i 这些看着像的字符；32 个字符，取模没有偏差
    static const char ALPHABET[] = "23456789abcdefghjkmnpqrstuvwxyzA";
    bootloader_random_enable();  // 射频还没开，需要它提供真随机
    for (int i = 0; i < 8; i++) password[i] = ALPHABET[esp_random() % 32];
    bootloader_random_disable();
    password[8] = 0;
    strcpy(url, "http://192.168.4.1");

    wifi_config_t config = {.ap = {.authmode = WIFI_AUTH_WPA2_PSK, .max_connection = 2, .channel = 1}};
    config.ap.ssid_len = strlen(ssid);
    memcpy(config.ap.ssid, ssid, config.ap.ssid_len);
    memcpy(config.ap.password, password, strlen(password));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_AP, &config));
    ESP_ERROR_CHECK(esp_wifi_start());
}

void platform_net_stop(void)
{
    stopping = true;
    esp_wifi_stop();
}
