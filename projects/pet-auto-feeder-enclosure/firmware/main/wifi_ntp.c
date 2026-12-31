#include "wifi_ntp.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "dns_server.h"
#include "esp_event.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_netif.h"
#include "esp_netif_sntp.h"
#include "esp_wifi.h"
#include "nvs_store.h"
#include "sdkconfig.h"

static const char *TAG = "wifi_ntp";

#define STA_MAX_RETRIES 5

static esp_netif_t  *s_sta_netif = NULL;
static esp_netif_t  *s_ap_netif = NULL;
static net_status_t  s_net;
static int           s_sta_retries = 0;
static bool          s_sntp_started = false;
static char          s_tz[FEEDER_TZ_LEN] = CONFIG_FEEDER_DEFAULT_TZ;

static void start_sntp_once(void)
{
    if (s_sntp_started) {
        return;
    }
    esp_sntp_config_t config = ESP_NETIF_SNTP_DEFAULT_CONFIG_MULTIPLE(
        2, ESP_SNTP_SERVER_LIST(CONFIG_FEEDER_NTP_SERVER_1, CONFIG_FEEDER_NTP_SERVER_2));
    if (esp_netif_sntp_init(&config) == ESP_OK) {
        s_sntp_started = true;
        ESP_LOGI(TAG, "SNTP started (%s, %s)",
                 CONFIG_FEEDER_NTP_SERVER_1, CONFIG_FEEDER_NTP_SERVER_2);
    }
}

static void wifi_event_handler(void *arg, esp_event_base_t event_base,
                               int32_t event_id, void *event_data)
{
    (void)arg;
    if (event_base == WIFI_EVENT && event_id == WIFI_EVENT_STA_START) {
        s_net.state = WIFI_STATE_STA_CONNECTING;
        (void)esp_wifi_connect();
    } else if (event_base == WIFI_EVENT && event_id == WIFI_EVENT_STA_DISCONNECTED) {
        if (s_sta_retries < STA_MAX_RETRIES) {
            s_sta_retries++;
            s_net.state = WIFI_STATE_STA_CONNECTING;
            ESP_LOGW(TAG, "STA disconnected, retry %d/%d", s_sta_retries, STA_MAX_RETRIES);
            (void)esp_wifi_connect();
        } else {
            ESP_LOGW(TAG, "STA retries exhausted, switching to SoftAP Captive Portal");
            (void)wifi_ntp_start_ap_portal();
        }
    } else if (event_base == IP_EVENT && event_id == IP_EVENT_STA_GOT_IP) {
        ip_event_got_ip_t *evt = (ip_event_got_ip_t *)event_data;
        s_sta_retries = 0;
        s_net.state = WIFI_STATE_STA_CONNECTED;
        snprintf(s_net.ip, sizeof(s_net.ip), IPSTR, IP2STR(&evt->ip_info.ip));
        ESP_LOGI(TAG, "STA connected! IP=%s", s_net.ip);
        dns_server_stop();
        start_sntp_once();
    }
}

static void build_ap_ssid(char *out, size_t cap)
{
    uint8_t mac[6] = {0};
    (void)esp_read_mac(mac, ESP_MAC_WIFI_SOFTAP);
    snprintf(out, cap, "%s-%02X%02X", CONFIG_FEEDER_AP_SSID_PREFIX, mac[4], mac[5]);
}

void wifi_ntp_set_timezone(const char *timezone)
{
    if (!timezone || timezone[0] == '\0') {
        return;
    }
    strncpy(s_tz, timezone, sizeof(s_tz) - 1);
    s_tz[sizeof(s_tz) - 1] = '\0';
    setenv("TZ", s_tz, 1);
    tzset();
    ESP_LOGI(TAG, "Timezone set to %s", s_tz);
}

esp_err_t wifi_ntp_init(const char *timezone)
{
    memset(&s_net, 0, sizeof(s_net));
    build_ap_ssid(s_net.ap_ssid, sizeof(s_net.ap_ssid));
    wifi_ntp_set_timezone(timezone ? timezone : CONFIG_FEEDER_DEFAULT_TZ);

    ESP_ERROR_CHECK(esp_netif_init());
    esp_err_t ev_err = esp_event_loop_create_default();
    if (ev_err != ESP_OK && ev_err != ESP_ERR_INVALID_STATE) {
        return ev_err;
    }

    s_sta_netif = esp_netif_create_default_wifi_sta();
    s_ap_netif = esp_netif_create_default_wifi_ap();
    (void)s_sta_netif;

    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&cfg));

    ESP_ERROR_CHECK(esp_event_handler_instance_register(
        WIFI_EVENT, ESP_EVENT_ANY_ID, &wifi_event_handler, NULL, NULL));
    ESP_ERROR_CHECK(esp_event_handler_instance_register(
        IP_EVENT, IP_EVENT_STA_GOT_IP, &wifi_event_handler, NULL, NULL));

    wifi_creds_t creds;
    (void)nvs_store_load_wifi(&creds);
    if (creds.configured && creds.ssid[0] != '\0') {
        ESP_LOGI(TAG, "Found saved Wi-Fi SSID '%s', connecting STA...", creds.ssid);
        return wifi_ntp_connect(creds.ssid, creds.password, false);
    }

    ESP_LOGI(TAG, "No Wi-Fi configured; starting SoftAP provisioning portal '%s'", s_net.ap_ssid);
    return wifi_ntp_start_ap_portal();
}

esp_err_t wifi_ntp_connect(const char *ssid, const char *password, bool persist)
{
    if (!ssid || ssid[0] == '\0') {
        return ESP_ERR_INVALID_ARG;
    }

    if (persist) {
        wifi_creds_t creds;
        memset(&creds, 0, sizeof(creds));
        strncpy(creds.ssid, ssid, sizeof(creds.ssid) - 1);
        if (password) {
            strncpy(creds.password, password, sizeof(creds.password) - 1);
        }
        creds.configured = true;
        ESP_ERROR_CHECK(nvs_store_save_wifi(&creds));
    }

    dns_server_stop();
    s_sta_retries = 0;
    strncpy(s_net.ssid, ssid, sizeof(s_net.ssid) - 1);
    s_net.ssid[sizeof(s_net.ssid) - 1] = '\0';
    s_net.state = WIFI_STATE_STA_CONNECTING;

    wifi_config_t sta_cfg;
    memset(&sta_cfg, 0, sizeof(sta_cfg));
    strncpy((char *)sta_cfg.sta.ssid, ssid, sizeof(sta_cfg.sta.ssid) - 1);
    if (password) {
        strncpy((char *)sta_cfg.sta.password, password, sizeof(sta_cfg.sta.password) - 1);
    }
    sta_cfg.sta.threshold.authmode = (password && password[0] != '\0')
                                         ? WIFI_AUTH_WPA2_PSK
                                         : WIFI_AUTH_OPEN;

    (void)esp_wifi_stop();
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA, &sta_cfg));
    return esp_wifi_start();
}

esp_err_t wifi_ntp_start_ap_portal(void)
{
    wifi_config_t ap_cfg;
    memset(&ap_cfg, 0, sizeof(ap_cfg));
    size_t ap_len = strlen(s_net.ap_ssid);
    if (ap_len > sizeof(ap_cfg.ap.ssid) - 1) {
        ap_len = sizeof(ap_cfg.ap.ssid) - 1;
    }
    memcpy(ap_cfg.ap.ssid, s_net.ap_ssid, ap_len);
    ap_cfg.ap.ssid[ap_len] = '\0';
    ap_cfg.ap.ssid_len = (uint8_t)ap_len;
    ap_cfg.ap.channel = 1;
    ap_cfg.ap.max_connection = 4;
    ap_cfg.ap.authmode = WIFI_AUTH_OPEN;

    (void)esp_wifi_stop();
    /* APSTA allows WiFi scanning while serving SoftAP captive portal */
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_APSTA));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_AP, &ap_cfg));
    ESP_ERROR_CHECK(esp_wifi_start());

    esp_netif_ip_info_t ip_info;
    memset(&ip_info, 0, sizeof(ip_info));
    if (s_ap_netif && esp_netif_get_ip_info(s_ap_netif, &ip_info) == ESP_OK) {
        snprintf(s_net.ip, sizeof(s_net.ip), IPSTR, IP2STR(&ip_info.ip));
        (void)dns_server_start(ip_info.ip.addr);
    } else {
        strncpy(s_net.ip, "192.168.4.1", sizeof(s_net.ip) - 1);
    }

    s_net.state = WIFI_STATE_AP_PORTAL;
    ESP_LOGI(TAG, "SoftAP Captive Portal active: SSID=%s IP=%s", s_net.ap_ssid, s_net.ip);
    return ESP_OK;
}

esp_err_t wifi_ntp_reset_credentials(void)
{
    ESP_LOGW(TAG, "Clearing saved Wi-Fi credentials and launching AP portal");
    (void)nvs_store_clear_wifi();
    s_net.ssid[0] = '\0';
    return wifi_ntp_start_ap_portal();
}

size_t wifi_ntp_scan(wifi_ap_info_t out[WIFI_SCAN_MAX_APS])
{
    if (!out) {
        return 0;
    }
    wifi_scan_config_t scan_cfg;
    memset(&scan_cfg, 0, sizeof(scan_cfg));
    if (esp_wifi_scan_start(&scan_cfg, true) != ESP_OK) {
        return 0;
    }
    uint16_t count = WIFI_SCAN_MAX_APS;
    wifi_ap_record_t records[WIFI_SCAN_MAX_APS];
    memset(records, 0, sizeof(records));
    if (esp_wifi_scan_get_ap_records(&count, records) != ESP_OK) {
        return 0;
    }
    for (uint16_t i = 0; i < count; i++) {
        memset(&out[i], 0, sizeof(out[i]));
        snprintf(out[i].ssid, sizeof(out[i].ssid), "%.*s",
                 (int)(sizeof(out[i].ssid) - 1), (const char *)records[i].ssid);
        out[i].rssi = records[i].rssi;
        out[i].open = (records[i].authmode == WIFI_AUTH_OPEN);
    }
    return (size_t)count;
}

bool wifi_ntp_get_local_time(struct tm *out_tm, int64_t *out_unix)
{
    time_t now = 0;
    time(&now);
    if (out_unix) {
        *out_unix = (int64_t)now;
    }
    if (out_tm) {
        localtime_r(&now, out_tm);
    }
    return ((int64_t)now > 1700000000LL);
}

void wifi_ntp_get_status(net_status_t *out)
{
    if (!out) {
        return;
    }
    if (s_net.state == WIFI_STATE_STA_CONNECTED) {
        wifi_ap_record_t ap_info;
        if (esp_wifi_sta_get_ap_info(&ap_info) == ESP_OK) {
            s_net.rssi = ap_info.rssi;
        }
    } else {
        s_net.rssi = 0;
    }

    struct tm lt;
    int64_t unix_ts = 0;
    bool synced = wifi_ntp_get_local_time(&lt, &unix_ts);
    s_net.ntp_synced = synced;
    s_net.unix_time = unix_ts;
    if (synced) {
        strftime(s_net.iso_time, sizeof(s_net.iso_time), "%Y-%m-%d %H:%M:%S", &lt);
    } else {
        strncpy(s_net.iso_time, "未同步", sizeof(s_net.iso_time) - 1);
    }

    *out = s_net;
}
