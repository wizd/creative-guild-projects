#include "wifi_ntp.h"

#include "esp_event.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_netif.h"
#include "esp_sntp.h"
#include "esp_wifi.h"
#include "nvs.h"
#include "nvs_flash.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static const char *TAG = "aqua_wifi_ntp";

#define WIFI_NVS_NS       "aqua_wifi"
#define WIFI_KEY_SSID     "ssid"
#define WIFI_KEY_PASS     "pass"
#define WIFI_MAX_RETRIES  6U

#ifndef CONFIG_AQUA_AP_SSID_PREFIX
#define CONFIG_AQUA_AP_SSID_PREFIX "AquariumCtrl"
#endif
#ifndef CONFIG_AQUA_DEFAULT_TZ
#define CONFIG_AQUA_DEFAULT_TZ "CST-8"
#endif
#ifndef CONFIG_AQUA_NTP_SERVER_PRIMARY
#define CONFIG_AQUA_NTP_SERVER_PRIMARY "ntp.aliyun.com"
#endif
#ifndef CONFIG_AQUA_NTP_SERVER_BACKUP
#define CONFIG_AQUA_NTP_SERVER_BACKUP "pool.ntp.org"
#endif

static aqua_net_status_t *s_net = NULL;
static uint8_t s_retry_count = 0;
static bool s_sntp_started = false;

static void start_sntp_if_needed(void)
{
    if (s_sntp_started) {
        return;
    }
    setenv("TZ", CONFIG_AQUA_DEFAULT_TZ, 1);
    tzset();

    esp_sntp_setoperatingmode(ESP_SNTP_OPMODE_POLL);
    esp_sntp_setservername(0, CONFIG_AQUA_NTP_SERVER_PRIMARY);
    esp_sntp_setservername(1, CONFIG_AQUA_NTP_SERVER_BACKUP);
    esp_sntp_init();
    s_sntp_started = true;
    ESP_LOGI(TAG, "SNTP started (%s / %s, TZ=%s)",
             CONFIG_AQUA_NTP_SERVER_PRIMARY, CONFIG_AQUA_NTP_SERVER_BACKUP,
             CONFIG_AQUA_DEFAULT_TZ);
}

static void enter_softap_provisioning(void)
{
    uint8_t mac[6] = {0};
    esp_read_mac(mac, ESP_MAC_WIFI_SOFTAP);

    wifi_config_t ap_cfg;
    memset(&ap_cfg, 0, sizeof(ap_cfg));
    snprintf((char *)ap_cfg.ap.ssid, sizeof(ap_cfg.ap.ssid), "%s-%02X%02X",
             CONFIG_AQUA_AP_SSID_PREFIX, mac[4], mac[5]);
    ap_cfg.ap.ssid_len = (uint8_t)strlen((char *)ap_cfg.ap.ssid);
    ap_cfg.ap.channel = 6;
    ap_cfg.ap.max_connection = 4;
    ap_cfg.ap.authmode = WIFI_AUTH_OPEN;

    esp_wifi_set_mode(WIFI_MODE_APSTA);
    esp_wifi_set_config(WIFI_IF_AP, &ap_cfg);
    esp_wifi_start();

    if (s_net != NULL) {
        s_net->ap_mode = true;
        s_net->wifi_connected = false;
        snprintf(s_net->ssid, sizeof(s_net->ssid), "%s", (char *)ap_cfg.ap.ssid);
        snprintf(s_net->ip_addr, sizeof(s_net->ip_addr), "192.168.4.1");
    }
    ESP_LOGW(TAG, "Provisioning SoftAP active: SSID=%s IP=192.168.4.1", (char *)ap_cfg.ap.ssid);
}

static void wifi_event_handler(void *arg, esp_event_base_t base,
                               int32_t event_id, void *event_data)
{
    (void)arg;
    if (base == WIFI_EVENT && event_id == WIFI_EVENT_STA_START) {
        esp_wifi_connect();
    } else if (base == WIFI_EVENT && event_id == WIFI_EVENT_STA_DISCONNECTED) {
        if (s_net != NULL) {
            s_net->wifi_connected = false;
            s_net->ip_addr[0] = '\0';
        }
        if (s_retry_count < WIFI_MAX_RETRIES) {
            s_retry_count++;
            ESP_LOGW(TAG, "STA disconnected, retry %u/%u", (unsigned)s_retry_count, (unsigned)WIFI_MAX_RETRIES);
            esp_wifi_connect();
        } else {
            ESP_LOGW(TAG, "STA connect retries exhausted, activating SoftAP provisioning");
            enter_softap_provisioning();
        }
    } else if (base == IP_EVENT && event_id == IP_EVENT_STA_GOT_IP) {
        ip_event_got_ip_t *ev = (ip_event_got_ip_t *)event_data;
        s_retry_count = 0;
        if (s_net != NULL) {
            s_net->wifi_connected = true;
            s_net->ap_mode = false;
            snprintf(s_net->ip_addr, sizeof(s_net->ip_addr), IPSTR, IP2STR(&ev->ip_info.ip));
        }
        ESP_LOGI(TAG, "STA Got IP: " IPSTR, IP2STR(&ev->ip_info.ip));
        start_sntp_if_needed();
    }
}

aqua_err_t aqua_wifi_ntp_init(aqua_net_status_t *net_status)
{
    s_net = net_status;
    if (s_net != NULL) {
        memset(s_net, 0, sizeof(*s_net));
    }

    if (esp_netif_init() != ESP_OK) {
        return AQUA_ERR_HW;
    }
    if (esp_event_loop_create_default() != ESP_OK) {
        return AQUA_ERR_HW;
    }
    esp_netif_create_default_wifi_sta();
    esp_netif_create_default_wifi_ap();

    wifi_init_config_t init_cfg = WIFI_INIT_CONFIG_DEFAULT();
    if (esp_wifi_init(&init_cfg) != ESP_OK) {
        return AQUA_ERR_HW;
    }

    esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, &wifi_event_handler, NULL);
    esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, &wifi_event_handler, NULL);

    /* Load saved credentials from NVS */
    char saved_ssid[33] = {0};
    char saved_pass[65] = {0};
    nvs_handle_t nvs = 0;
    bool has_creds = false;
    if (nvs_open(WIFI_NVS_NS, NVS_READONLY, &nvs) == ESP_OK) {
        size_t slen = sizeof(saved_ssid);
        size_t plen = sizeof(saved_pass);
        if (nvs_get_str(nvs, WIFI_KEY_SSID, saved_ssid, &slen) == ESP_OK && saved_ssid[0] != '\0') {
            (void)nvs_get_str(nvs, WIFI_KEY_PASS, saved_pass, &plen);
            has_creds = true;
        }
        nvs_close(nvs);
    }

    if (has_creds) {
        wifi_config_t sta_cfg;
        memset(&sta_cfg, 0, sizeof(sta_cfg));
        snprintf((char *)sta_cfg.sta.ssid, sizeof(sta_cfg.sta.ssid), "%s", saved_ssid);
        snprintf((char *)sta_cfg.sta.password, sizeof(sta_cfg.sta.password), "%s", saved_pass);
        sta_cfg.sta.threshold.authmode = (saved_pass[0] != '\0') ? WIFI_AUTH_WPA2_PSK : WIFI_AUTH_OPEN;

        esp_wifi_set_mode(WIFI_MODE_STA);
        esp_wifi_set_config(WIFI_IF_STA, &sta_cfg);
        esp_wifi_start();
        if (s_net != NULL) {
            snprintf(s_net->ssid, sizeof(s_net->ssid), "%s", saved_ssid);
        }
        ESP_LOGI(TAG, "Connecting to saved WiFi SSID=%s", saved_ssid);
    } else {
        enter_softap_provisioning();
    }

    return AQUA_OK;
}

aqua_err_t aqua_wifi_save_credentials(const char *ssid, const char *password)
{
    if (ssid == NULL || ssid[0] == '\0' || strlen(ssid) > 32U) {
        return AQUA_ERR_INVALID_ARG;
    }
    const char *pw = (password != NULL) ? password : "";
    if (strlen(pw) > 64U) {
        return AQUA_ERR_INVALID_ARG;
    }

    nvs_handle_t nvs = 0;
    if (nvs_open(WIFI_NVS_NS, NVS_READWRITE, &nvs) != ESP_OK) {
        return AQUA_ERR_HW;
    }
    nvs_set_str(nvs, WIFI_KEY_SSID, ssid);
    nvs_set_str(nvs, WIFI_KEY_PASS, pw);
    nvs_commit(nvs);
    nvs_close(nvs);

    wifi_config_t sta_cfg;
    memset(&sta_cfg, 0, sizeof(sta_cfg));
    snprintf((char *)sta_cfg.sta.ssid, sizeof(sta_cfg.sta.ssid), "%s", ssid);
    snprintf((char *)sta_cfg.sta.password, sizeof(sta_cfg.sta.password), "%s", pw);
    s_retry_count = 0;
    esp_wifi_set_mode(WIFI_MODE_APSTA);
    esp_wifi_set_config(WIFI_IF_STA, &sta_cfg);
    esp_wifi_connect();

    if (s_net != NULL) {
        snprintf(s_net->ssid, sizeof(s_net->ssid), "%s", ssid);
    }
    return AQUA_OK;
}

aqua_err_t aqua_wifi_reset_provisioning(void)
{
    nvs_handle_t nvs = 0;
    if (nvs_open(WIFI_NVS_NS, NVS_READWRITE, &nvs) == ESP_OK) {
        nvs_erase_all(nvs);
        nvs_commit(nvs);
        nvs_close(nvs);
    }
    s_retry_count = WIFI_MAX_RETRIES;
    esp_wifi_disconnect();
    enter_softap_provisioning();
    return AQUA_OK;
}

void aqua_wifi_ntp_poll(aqua_net_status_t *net_status)
{
    if (net_status == NULL) {
        return;
    }
    if (net_status->wifi_connected) {
        wifi_ap_record_t ap_info;
        if (esp_wifi_sta_get_ap_info(&ap_info) == ESP_OK) {
            net_status->rssi_dbm = ap_info.rssi;
        }
    }
    time_t now = time(NULL);
    net_status->ntp_synced = (now > 1704067200LL); /* >= 2024-01-01 */
}

bool aqua_wifi_get_localtime(uint64_t *out_epoch_s, int32_t *out_day_of_year,
                             uint16_t *out_minute_of_day)
{
    time_t now = time(NULL);
    if (out_epoch_s != NULL) {
        *out_epoch_s = (now > 0) ? (uint64_t)now : 0ULL;
    }
    if (now < 1704067200LL) {
        if (out_day_of_year != NULL) {
            *out_day_of_year = 0;
        }
        if (out_minute_of_day != NULL) {
            *out_minute_of_day = 0;
        }
        return false;
    }
    struct tm tm_now;
    localtime_r(&now, &tm_now);
    if (out_day_of_year != NULL) {
        *out_day_of_year = (int32_t)(tm_now.tm_year * 366 + tm_now.tm_yday);
    }
    if (out_minute_of_day != NULL) {
        *out_minute_of_day = (uint16_t)(tm_now.tm_hour * 60 + tm_now.tm_min);
    }
    return true;
}
