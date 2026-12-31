#include "wifi_prov.h"
#include "board_config.h"

#include "esp_event.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_netif.h"
#include "esp_sntp.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "mdns.h"
#include "nvs.h"
#include "sdkconfig.h"

#include <stdio.h>
#include <string.h>

static const char *TAG = "wifi_prov";

#define WIFI_NVS_NAMESPACE   "db_wifi"
#define WIFI_MAX_RETRY       6U

#ifndef CONFIG_DOORBELL_AP_SSID_PREFIX
#define CONFIG_DOORBELL_AP_SSID_PREFIX "Doorbell-Setup"
#endif

#ifndef CONFIG_DOORBELL_MDNS_HOSTNAME
#define CONFIG_DOORBELL_MDNS_HOSTNAME "doorbell"
#endif

static SemaphoreHandle_t s_wifi_lock = NULL;
static wifi_prov_status_t s_status;
static uint32_t s_retry_count = 0;
static bool s_mdns_started = false;
static bool s_sntp_started = false;

static void start_mdns_and_sntp(void)
{
    if (!s_mdns_started) {
        if (mdns_init() == ESP_OK) {
            (void)mdns_hostname_set(CONFIG_DOORBELL_MDNS_HOSTNAME);
            (void)mdns_instance_name_set("Maker Guild #27 Smart Doorbell");
            (void)mdns_service_add(NULL, "_http", "_tcp", DOORBELL_HTTP_PORT, NULL, 0);
            s_mdns_started = true;
            ESP_LOGI(TAG, "mDNS started: http://%s.local", CONFIG_DOORBELL_MDNS_HOSTNAME);
        }
    }
    if (!s_sntp_started) {
        esp_sntp_setoperatingmode(ESP_SNTP_OPMODE_POLL);
        esp_sntp_setservername(0, "pool.ntp.org");
        esp_sntp_setservername(1, "ntp.aliyun.com");
        esp_sntp_init();
        s_sntp_started = true;
    }
}

static void wifi_event_handler(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg;
    if (base == WIFI_EVENT && id == WIFI_EVENT_STA_START) {
        xSemaphoreTake(s_wifi_lock, portMAX_DELAY);
        s_status.state = WIFI_STATE_CONNECTING;
        xSemaphoreGive(s_wifi_lock);
        (void)esp_wifi_connect();
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) {
        s_retry_count++;
        if (s_retry_count <= WIFI_MAX_RETRY) {
            ESP_LOGW(TAG, "WiFi disconnected, retry %u/%u", (unsigned)s_retry_count, WIFI_MAX_RETRY);
            (void)esp_wifi_connect();
        } else {
            ESP_LOGW(TAG, "STA retries exhausted — switching to SoftAP provisioning");
            (void)wifi_prov_start_ap();
        }
    } else if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
        ip_event_got_ip_t *ev = (ip_event_got_ip_t *)data;
        s_retry_count = 0;
        xSemaphoreTake(s_wifi_lock, portMAX_DELAY);
        s_status.state = WIFI_STATE_CONNECTED;
        snprintf(s_status.ip_addr, sizeof(s_status.ip_addr), IPSTR, IP2STR(&ev->ip_info.ip));
        xSemaphoreGive(s_wifi_lock);
        ESP_LOGI(TAG, "Connected to %s, IP=%s", s_status.ssid, s_status.ip_addr);
        start_mdns_and_sntp();
    }
}

static bool load_nvs_credentials(char *ssid, size_t ssid_cap, char *pass, size_t pass_cap)
{
    nvs_handle_t h;
    if (nvs_open(WIFI_NVS_NAMESPACE, NVS_READONLY, &h) != ESP_OK) {
        return false;
    }
    size_t slen = ssid_cap;
    size_t plen = pass_cap;
    esp_err_t e1 = nvs_get_str(h, "ssid", ssid, &slen);
    esp_err_t e2 = nvs_get_str(h, "pass", pass, &plen);
    nvs_close(h);
    if (e1 != ESP_OK || ssid[0] == '\0') {
        return false;
    }
    if (e2 != ESP_OK) {
        pass[0] = '\0';
    }
    return true;
}

esp_err_t wifi_prov_start_ap(void)
{
    uint8_t mac[6] = {0};
    (void)esp_read_mac(mac, ESP_MAC_WIFI_SOFTAP);
    char ap_ssid[33];
    snprintf(ap_ssid, sizeof(ap_ssid), "%s-%02X%02X", CONFIG_DOORBELL_AP_SSID_PREFIX, mac[4], mac[5]);

    wifi_config_t ap_cfg;
    memset(&ap_cfg, 0, sizeof(ap_cfg));
    snprintf((char *)ap_cfg.ap.ssid, sizeof(ap_cfg.ap.ssid), "%s", ap_ssid);
    ap_cfg.ap.ssid_len       = (uint8_t)strlen(ap_ssid);
    ap_cfg.ap.channel        = 6;
    ap_cfg.ap.max_connection = 4;
    ap_cfg.ap.authmode       = WIFI_AUTH_OPEN; /* Captive portal open AP during setup */

    (void)esp_wifi_stop();
    /* APSTA allows WiFi scan API while serving provisioning portal on 192.168.4.1 */
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_APSTA));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_AP, &ap_cfg));
    ESP_ERROR_CHECK(esp_wifi_start());

    xSemaphoreTake(s_wifi_lock, portMAX_DELAY);
    s_status.state = WIFI_STATE_PROVISIONING_AP;
    snprintf(s_status.ap_ssid, sizeof(s_status.ap_ssid), "%s", ap_ssid);
    snprintf(s_status.ip_addr, sizeof(s_status.ip_addr), "192.168.4.1");
    xSemaphoreGive(s_wifi_lock);

    ESP_LOGI(TAG, "Provisioning SoftAP active: SSID=%s, Portal=http://192.168.4.1", ap_ssid);
    return ESP_OK;
}

static esp_err_t start_sta_connect(const char *ssid, const char *password)
{
    wifi_config_t sta_cfg;
    memset(&sta_cfg, 0, sizeof(sta_cfg));
    snprintf((char *)sta_cfg.sta.ssid, sizeof(sta_cfg.sta.ssid), "%s", ssid);
    snprintf((char *)sta_cfg.sta.password, sizeof(sta_cfg.sta.password), "%s", password ? password : "");
    sta_cfg.sta.threshold.authmode = (password && password[0]) ? WIFI_AUTH_WPA2_PSK : WIFI_AUTH_OPEN;

    s_retry_count = 0;
    (void)esp_wifi_stop();
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA, &sta_cfg));
    ESP_ERROR_CHECK(esp_wifi_start());

    xSemaphoreTake(s_wifi_lock, portMAX_DELAY);
    s_status.state = WIFI_STATE_CONNECTING;
    snprintf(s_status.ssid, sizeof(s_status.ssid), "%s", ssid);
    xSemaphoreGive(s_wifi_lock);
    return ESP_OK;
}

esp_err_t wifi_prov_init(void)
{
    if (!s_wifi_lock) {
        s_wifi_lock = xSemaphoreCreateMutex();
        if (!s_wifi_lock) {
            return ESP_ERR_NO_MEM;
        }
    }
    memset(&s_status, 0, sizeof(s_status));

    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    (void)esp_netif_create_default_wifi_sta();
    (void)esp_netif_create_default_wifi_ap();

    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&cfg));
    ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, &wifi_event_handler, NULL));
    ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, &wifi_event_handler, NULL));

    char ssid[33] = {0};
    char pass[65] = {0};
    if (load_nvs_credentials(ssid, sizeof(ssid), pass, sizeof(pass))) {
        ESP_LOGI(TAG, "Found saved WiFi credentials for SSID '%s'", ssid);
        return start_sta_connect(ssid, pass);
    }

    ESP_LOGI(TAG, "No WiFi credentials in NVS — entering SoftAP provisioning");
    return wifi_prov_start_ap();
}

esp_err_t wifi_prov_save_and_connect(const char *ssid, const char *password)
{
    if (!ssid || ssid[0] == '\0') {
        return ESP_ERR_INVALID_ARG;
    }
    nvs_handle_t h;
    esp_err_t err = nvs_open(WIFI_NVS_NAMESPACE, NVS_READWRITE, &h);
    if (err != ESP_OK) {
        return err;
    }
    err = nvs_set_str(h, "ssid", ssid);
    if (err == ESP_OK) {
        err = nvs_set_str(h, "pass", password ? password : "");
    }
    if (err == ESP_OK) {
        err = nvs_commit(h);
    }
    nvs_close(h);
    if (err != ESP_OK) {
        return err;
    }
    return start_sta_connect(ssid, password);
}

esp_err_t wifi_prov_reset_credentials(void)
{
    nvs_handle_t h;
    if (nvs_open(WIFI_NVS_NAMESPACE, NVS_READWRITE, &h) == ESP_OK) {
        (void)nvs_erase_all(h);
        (void)nvs_commit(h);
        nvs_close(h);
    }
    return wifi_prov_start_ap();
}

size_t wifi_prov_scan(wifi_scan_item_t *items, size_t max_items)
{
    if (!items || max_items == 0) {
        return 0;
    }
    wifi_scan_config_t scan_cfg = {
        .ssid        = NULL,
        .bssid       = NULL,
        .channel     = 0,
        .show_hidden = false,
    };
    if (esp_wifi_scan_start(&scan_cfg, true) != ESP_OK) {
        return 0;
    }
    uint16_t count = (uint16_t)(max_items > 20U ? 20U : max_items);
    wifi_ap_record_t records[20];
    if (esp_wifi_scan_get_ap_records(&count, records) != ESP_OK) {
        return 0;
    }
    for (uint16_t i = 0; i < count; ++i) {
        snprintf(items[i].ssid, sizeof(items[i].ssid), "%s", (const char *)records[i].ssid);
        items[i].rssi     = records[i].rssi;
        items[i].authmode = (uint8_t)records[i].authmode;
    }
    return (size_t)count;
}

void wifi_prov_get_status(wifi_prov_status_t *out)
{
    if (!out) {
        return;
    }
    xSemaphoreTake(s_wifi_lock, portMAX_DELAY);
    *out = s_status;
    if (out->state == WIFI_STATE_CONNECTED) {
        wifi_ap_record_t ap;
        if (esp_wifi_sta_get_ap_info(&ap) == ESP_OK) {
            out->rssi = ap.rssi;
        }
    }
    xSemaphoreGive(s_wifi_lock);
}
