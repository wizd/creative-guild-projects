#include <string.h>
#include "esp_event.h"
#include "esp_log.h"
#include "esp_netif.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "net.h"
#include "settings.h"

static const char *TAG = "wifi";
#define FALLBACK_US (5 * 60 * 1000000LL) /* offline this long -> also open the setup AP */

static esp_timer_handle_t retry_timer, fallback_timer;
static volatile bool up, ap;
static int backoff_s = 1;
static char ip[16] = "0.0.0.0", ap_ssid[20];

bool net_up(void) { return up; }
bool net_ap_active(void) { return ap; }
const char *net_ip(void) { return up || !ap ? ip : "192.168.4.1"; }
const char *net_ssid(void) { return up || !ap ? settings.wifi_ssid : ap_ssid; }

int net_rssi(void)
{
    int r = 0;
    return up && esp_wifi_sta_get_rssi(&r) == ESP_OK ? r : 0;
}

static void ap_on(bool with_sta)
{
    wifi_config_t c = {.ap = {.max_connection = 4, .channel = 1, .authmode = WIFI_AUTH_WPA2_PSK}};
    snprintf(ap_ssid, sizeof ap_ssid, "EnvMon-%s", device_id + 7);
    strlcpy((char *)c.ap.ssid, ap_ssid, sizeof c.ap.ssid);
    strlcpy((char *)c.ap.password, admin_code, sizeof c.ap.password);
    ESP_ERROR_CHECK(esp_wifi_set_mode(with_sta ? WIFI_MODE_APSTA : WIFI_MODE_AP));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_AP, &c));
    ap = true;
    ESP_LOGI(TAG, "setup AP %s, http://192.168.4.1", ap_ssid);
}

static void on_retry(void *arg)
{
    wifi_sta_list_t l;
    if (ap && esp_wifi_ap_get_sta_list(&l) == ESP_OK && l.num > 0) {
        /* somebody is using the setup AP: scanning would kick them off the channel */
        esp_timer_start_once(retry_timer, 15 * 1000000);
        return;
    }
    esp_wifi_connect();
}

static void on_fallback(void *arg)
{
    if (!up && !ap) ap_on(true);
}

static void on_event(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    if (base == WIFI_EVENT && id == WIFI_EVENT_STA_START) {
        esp_wifi_connect();
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) {
        const wifi_event_sta_disconnected_t *d = data;
        if (up) esp_timer_start_once(fallback_timer, FALLBACK_US);
        up = false;
        ESP_LOGW(TAG, "disconnected (reason %d), retry in %d s", d->reason, backoff_s);
        esp_timer_stop(retry_timer);
        esp_timer_start_once(retry_timer, backoff_s * 1000000LL);
        backoff_s = backoff_s < 16 ? backoff_s * 2 : 30;
    } else if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
        const ip_event_got_ip_t *e = data;
        snprintf(ip, sizeof ip, IPSTR, IP2STR(&e->ip_info.ip));
        up = true;
        backoff_s = 1;
        esp_timer_stop(fallback_timer);
        if (ap) {
            ap = false;
            esp_wifi_set_mode(WIFI_MODE_STA);
        }
        ESP_LOGI(TAG, "connected, http://%s or http://%s.local", ip, settings.hostname);
    }
}

void net_start(void)
{
    esp_netif_t *sta = esp_netif_create_default_wifi_sta();
    esp_netif_create_default_wifi_ap();
    esp_netif_set_hostname(sta, settings.hostname);
    const wifi_init_config_t ic = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&ic));
    ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM)); /* credentials live in our own namespace */
    ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, on_event, NULL));
    ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, on_event, NULL));
    const esp_timer_create_args_t rt = {.callback = on_retry, .name = "wifi_retry"}, ft = {.callback = on_fallback, .name = "wifi_ap"};
    ESP_ERROR_CHECK(esp_timer_create(&rt, &retry_timer));
    ESP_ERROR_CHECK(esp_timer_create(&ft, &fallback_timer));

    if (settings.wifi_ssid[0]) {
        wifi_config_t c = {.sta = {.scan_method = WIFI_ALL_CHANNEL_SCAN, .sort_method = WIFI_CONNECT_AP_BY_SIGNAL, .pmf_cfg.capable = true}};
        /* both fields may legally fill the whole array without a terminator */
        memcpy(c.sta.ssid, settings.wifi_ssid, strnlen(settings.wifi_ssid, sizeof c.sta.ssid));
        memcpy(c.sta.password, settings.wifi_pass, strlen(settings.wifi_pass));
        c.sta.threshold.authmode = settings.wifi_pass[0] ? WIFI_AUTH_WPA_PSK : WIFI_AUTH_OPEN;
        ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
        ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA, &c));
        esp_timer_start_once(fallback_timer, FALLBACK_US);
    } else {
        ap_on(false);
    }
    ESP_ERROR_CHECK(esp_wifi_start());
}
