#include "net.h"

#include <stdio.h>
#include <string.h>

#include "esp_event.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_netif.h"
#include "esp_netif_sntp.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "lwip/sockets.h"
#include "store.h"
#if CONFIG_POMO_QEMU
#include "esp_eth.h"
#endif

#define FAST_RETRIES 4        // then open the setup network and keep trying slowly
#define RETRY_DELAY_US 15000000

static const char *TAG = "net";
static portMUX_TYPE lock = portMUX_INITIALIZER_UNLOCKED;
static net_info_t info;

void net_get_info(net_info_t *out)
{
    taskENTER_CRITICAL(&lock);
    *out = info;
    taskEXIT_CRITICAL(&lock);
}

static void set_state(ui_net_t state, const esp_ip4_addr_t *ip)
{
    char text[16] = "";
    if (ip)
        snprintf(text, sizeof text, IPSTR, IP2STR(ip));
    taskENTER_CRITICAL(&lock);
    info.state = state;
    memcpy(info.ip, text, sizeof text);
    taskEXIT_CRITICAL(&lock);
}

static void start_ntp(const char *server)
{
    static char name[sizeof((settings_t *)0)->ntp]; // SNTP keeps the pointer
    strlcpy(name, server, sizeof name);
    esp_sntp_config_t cfg = ESP_NETIF_SNTP_DEFAULT_CONFIG_MULTIPLE(2, ESP_SNTP_SERVER_LIST(name, "pool.ntp.org"));
    cfg.start = true;
    ESP_ERROR_CHECK(esp_netif_sntp_init(&cfg));
}

#if CONFIG_POMO_QEMU

static void on_ip(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    set_state(UI_NET_ONLINE, &((ip_event_got_ip_t *)data)->ip_info.ip);
    ESP_LOGI(TAG, "online");
}

void net_start(const settings_t *settings)
{
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    set_state(UI_NET_CONNECTING, NULL);
    esp_netif_config_t netif_cfg = ESP_NETIF_DEFAULT_ETH();
    esp_netif_t *netif = esp_netif_new(&netif_cfg);
    eth_mac_config_t mac_cfg = ETH_MAC_DEFAULT_CONFIG();
    eth_phy_config_t phy_cfg = ETH_PHY_DEFAULT_CONFIG();
    phy_cfg.autonego_timeout_ms = 100;
    esp_eth_config_t eth_cfg = ETH_DEFAULT_CONFIG(esp_eth_mac_new_openeth(&mac_cfg), esp_eth_phy_new_dp83848(&phy_cfg));
    esp_eth_handle_t eth;
    ESP_ERROR_CHECK(esp_eth_driver_install(&eth_cfg, &eth));
    ESP_ERROR_CHECK(esp_netif_attach(netif, esp_eth_new_netif_glue(eth)));
    ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT, IP_EVENT_ETH_GOT_IP, on_ip, NULL));
    ESP_ERROR_CHECK(esp_eth_start(eth));
    start_ntp(settings->ntp);
}

void net_stop(void) {}

#else

static esp_timer_handle_t retry_timer;
static int failures;
static bool ap_open, stopping;

// Captive portal: answer every A query with our own address.
static void dns_task(void *arg)
{
    int sock = socket(AF_INET, SOCK_DGRAM, 0);
    struct sockaddr_in addr = {.sin_family = AF_INET, .sin_port = htons(53), .sin_addr.s_addr = htonl(INADDR_ANY)};
    if (sock < 0 || bind(sock, (struct sockaddr *)&addr, sizeof addr) < 0) {
        ESP_LOGE(TAG, "DNS socket failed, open http://192.168.4.1 by hand");
        vTaskDelete(NULL);
    }
    static const uint8_t answer[] = {0xC0, 12, 0, 1, 0, 1, 0, 0, 0, 30, 0, 4, 192, 168, 4, 1};
    uint8_t buf[256];
    while (true) {
        struct sockaddr_in from;
        socklen_t from_len = sizeof from;
        int len = recvfrom(sock, buf, sizeof buf - sizeof answer, 0, (struct sockaddr *)&from, &from_len);
        // One plain question only: header, then labels up to the zero byte, type and class.
        if (len < 17 || (buf[2] & 0xF8) || buf[4] || buf[5] != 1)
            continue;
        int end = 12;
        while (end < len && buf[end])
            end += buf[end] + 1;
        if (end + 5 > len)
            continue;
        bool is_a = buf[end + 1] == 0 && buf[end + 2] == 1;
        end += 5;
        buf[2] = 0x84;
        buf[3] = 0;
        memset(buf + 6, 0, 6);
        if (is_a) {
            buf[7] = 1;
            memcpy(buf + end, answer, sizeof answer);
            end += sizeof answer;
        }
        sendto(sock, buf, end, 0, (struct sockaddr *)&from, from_len);
    }
}

static void open_setup_network(bool keep_station)
{
    if (ap_open)
        return;
    ap_open = true;
    uint8_t mac[6];
    ESP_ERROR_CHECK(esp_read_mac(mac, ESP_MAC_WIFI_SOFTAP));
    wifi_config_t cfg = {.ap = {.max_connection = 3, .authmode = WIFI_AUTH_WPA2_PSK, .channel = 1}};
    cfg.ap.ssid_len = snprintf((char *)cfg.ap.ssid, sizeof cfg.ap.ssid, "Pomodoro-%02X%02X", mac[4], mac[5]);
    char password[9];
    store_ap_password(password);
    strlcpy((char *)cfg.ap.password, password, sizeof cfg.ap.password);
    ESP_ERROR_CHECK(esp_wifi_set_mode(keep_station ? WIFI_MODE_APSTA : WIFI_MODE_AP));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_AP, &cfg));

    const esp_ip4_addr_t ip = {.addr = ESP_IP4TOADDR(192, 168, 4, 1)};
    set_state(UI_NET_SETUP, &ip);
    taskENTER_CRITICAL(&lock);
    memcpy(info.ap_ssid, cfg.ap.ssid, cfg.ap.ssid_len + 1);
    memcpy(info.ap_password, password, sizeof password);
    taskEXIT_CRITICAL(&lock);
    static bool dns_running;
    if (!dns_running)
        dns_running = xTaskCreate(dns_task, "dns", 3072, NULL, 3, NULL) == pdPASS;
    ESP_LOGI(TAG, "setup network %s is up", cfg.ap.ssid);
}

static void on_event(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    if (stopping)
        return;
    if (base == WIFI_EVENT && id == WIFI_EVENT_STA_START) {
        esp_wifi_connect();
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) {
        ESP_LOGW(TAG, "disconnected, reason %d", ((wifi_event_sta_disconnected_t *)data)->reason);
        if (!ap_open)
            set_state(UI_NET_CONNECTING, NULL);
        if (++failures <= FAST_RETRIES) {
            esp_wifi_connect();
            return;
        }
        open_setup_network(true);
        esp_timer_start_once(retry_timer, RETRY_DELAY_US);
    } else if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
        failures = 0;
        if (ap_open) {
            ap_open = false;
            esp_wifi_set_mode(WIFI_MODE_STA);
            taskENTER_CRITICAL(&lock);
            info.ap_ssid[0] = info.ap_password[0] = 0;
            taskEXIT_CRITICAL(&lock);
        }
        set_state(UI_NET_ONLINE, &((ip_event_got_ip_t *)data)->ip_info.ip);
        ESP_LOGI(TAG, "online");
    }
}

static void retry(void *arg)
{
    // A scan would throw phones off the setup network, so wait while someone is using it.
    wifi_sta_list_t clients;
    if (ap_open && esp_wifi_ap_get_sta_list(&clients) == ESP_OK && clients.num > 0)
        esp_timer_start_once(retry_timer, RETRY_DELAY_US);
    else
        esp_wifi_connect();
}

void net_start(const settings_t *settings)
{
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    esp_netif_t *sta = esp_netif_create_default_wifi_sta();
    esp_netif_create_default_wifi_ap();
    esp_netif_set_hostname(sta, "pomodoro");
    const esp_timer_create_args_t timer = {.callback = retry, .name = "wifi_retry"};
    ESP_ERROR_CHECK(esp_timer_create(&timer, &retry_timer));

    const wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&init));
    ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));
    ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, on_event, NULL));
    ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, on_event, NULL));

    if (settings->ssid[0]) {
        wifi_config_t cfg = {.sta = {.scan_method = WIFI_ALL_CHANNEL_SCAN}};
        // Both fields may use their full width without a terminator.
        memcpy(cfg.sta.ssid, settings->ssid, strnlen(settings->ssid, sizeof cfg.sta.ssid));
        memcpy(cfg.sta.password, settings->password, strnlen(settings->password, sizeof cfg.sta.password));
        set_state(UI_NET_CONNECTING, NULL);
        ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
        ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA, &cfg));
    } else {
        open_setup_network(false);
    }
    ESP_ERROR_CHECK(esp_wifi_start());
    esp_wifi_set_ps(WIFI_PS_MAX_MODEM);
    esp_wifi_set_max_tx_power(60); // 15 dBm: plenty indoors and easier on a small battery
    start_ntp(settings->ntp);
}

void net_stop(void)
{
    stopping = true;
    esp_wifi_stop();
}

#endif
