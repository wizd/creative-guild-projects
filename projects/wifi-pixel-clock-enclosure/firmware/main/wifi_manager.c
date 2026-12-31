#include "wifi_manager.h"

#include "app_state.h"
#include "esp_event.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_netif.h"
#include "esp_system.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "lwip/inet.h"
#include "lwip/sockets.h"
#include "mdns.h"
#include "ntp_service.h"
#include "sdkconfig.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const char *TAG = "wifi_mgr";

#define MAX_STA_RETRIES 6u
#define DNS_PORT        53

static esp_netif_t *s_sta_netif = NULL;
static esp_netif_t *s_ap_netif = NULL;
static uint8_t s_retry_count = 0u;
static char s_ap_ssid[33] = "GUILD16-0000";
static bool s_dns_running = false;
static bool s_mdns_started = false;

static void start_mdns_once(void)
{
    if (s_mdns_started) {
        return;
    }
    if (mdns_init() == ESP_OK) {
        mdns_hostname_set("guild16");
        mdns_instance_name_set("GUILD 16 WiFi Pixel Clock");
        mdns_service_add(NULL, "_http", "_tcp", 80, NULL, 0);
        s_mdns_started = true;
        ESP_LOGI(TAG, "mDNS started: http://guild16.local");
    }
}

/* Minimal RFC1035 Captive Portal DNS responder: replies 192.168.4.1 to all A queries */
static void captive_dns_task(void *arg)
{
    (void)arg;
    int sock = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP);
    if (sock < 0) {
        ESP_LOGE(TAG, "Captive DNS socket creation failed");
        s_dns_running = false;
        vTaskDelete(NULL);
        return;
    }

    struct sockaddr_in addr;
    memset(&addr, 0, sizeof(addr));
    addr.sin_family = AF_INET;
    addr.sin_addr.s_addr = htonl(INADDR_ANY);
    addr.sin_port = htons(DNS_PORT);

    if (bind(sock, (struct sockaddr *)&addr, sizeof(addr)) < 0) {
        ESP_LOGE(TAG, "Captive DNS bind :53 failed");
        close(sock);
        s_dns_running = false;
        vTaskDelete(NULL);
        return;
    }

    ESP_LOGI(TAG, "Captive Portal DNS responder active on UDP :53 -> 192.168.4.1");

    uint8_t rx[512];
    uint8_t tx[512];
    while (s_dns_running) {
        struct sockaddr_in client;
        socklen_t clen = sizeof(client);
        int len = recvfrom(sock, rx, sizeof(rx), 0, (struct sockaddr *)&client, &clen);
        if (len < 12 || len > 480) {
            continue;
        }

        /* Walk QNAME safely to find end of question section */
        int pos = 12;
        while (pos < len && rx[pos] != 0) {
            uint8_t label_len = rx[pos];
            if ((label_len & 0xC0u) != 0u || pos + 1 + label_len >= len) {
                pos = len;
                break;
            }
            pos += 1 + label_len;
        }
        /* Need trailing 0x00 + QTYPE(2) + QCLASS(2) */
        if (pos + 5 > len) {
            continue;
        }
        int q_end = pos + 5;
        if (q_end + 16 > (int)sizeof(tx)) {
            continue;
        }

        memcpy(tx, rx, (size_t)q_end);
        tx[2] = 0x81u; /* Standard response, recursion desired */
        tx[3] = 0x80u; /* No error */
        tx[6] = 0x00u; /* ANCOUNT = 1 */
        tx[7] = 0x01u;
        tx[8] = 0x00u;
        tx[9] = 0x00u;
        tx[10] = 0x00u;
        tx[11] = 0x00u;

        /* Answer RR: pointer to QNAME (0xC00C), TYPE A, CLASS IN, TTL 30s, IP 192.168.4.1 */
        static const uint8_t answer[16] = {
            0xC0, 0x0C,
            0x00, 0x01,
            0x00, 0x01,
            0x00, 0x00, 0x00, 0x1E,
            0x00, 0x04,
            192, 168, 4, 1
        };
        memcpy(tx + q_end, answer, sizeof(answer));
        (void)sendto(sock, tx, (size_t)(q_end + 16), 0, (struct sockaddr *)&client, clen);
    }

    close(sock);
    vTaskDelete(NULL);
}

static void start_ap_provisioning_mode(void)
{
    ESP_LOGW(TAG, "Entering SoftAP provisioning mode: %s (192.168.4.1)", s_ap_ssid);

    wifi_config_t ap_cfg;
    memset(&ap_cfg, 0, sizeof(ap_cfg));
    strncpy((char *)ap_cfg.ap.ssid, s_ap_ssid, sizeof(ap_cfg.ap.ssid) - 1u);
    ap_cfg.ap.ssid_len = (uint8_t)strlen(s_ap_ssid);
    ap_cfg.ap.channel = 6;
    ap_cfg.ap.max_connection = 4;

#ifdef CONFIG_GUILD16_AP_PASSWORD
    const char *ap_pass = CONFIG_GUILD16_AP_PASSWORD;
#else
    const char *ap_pass = "";
#endif
    if (strlen(ap_pass) >= 8u) {
        strncpy((char *)ap_cfg.ap.password, ap_pass, sizeof(ap_cfg.ap.password) - 1u);
        ap_cfg.ap.authmode = WIFI_AUTH_WPA2_PSK;
    } else {
        ap_cfg.ap.authmode = WIFI_AUTH_OPEN;
    }

    /* APSTA allows WiFi scanning while serving the Captive Portal */
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_APSTA));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_AP, &ap_cfg));

    app_state_set_wifi_status(true, false, 0, "192.168.4.1", s_ap_ssid);
    app_state_set_overlay(CLOCK_OVERLAY_AP_MODE, 0u, false);

    if (!s_dns_running) {
        s_dns_running = true;
        xTaskCreate(captive_dns_task, "captive_dns", 4096, NULL, 4, NULL);
    }
}

static void wifi_event_handler(void *arg,
                               esp_event_base_t event_base,
                               int32_t event_id,
                               void *event_data)
{
    (void)arg;
    if (event_base == WIFI_EVENT && event_id == WIFI_EVENT_STA_START) {
        wifi_creds_t creds;
        app_state_get_wifi_creds(&creds);
        if (creds.configured) {
            app_state_set_overlay(CLOCK_OVERLAY_WIFI_CONNECTING, 0u, false);
            esp_wifi_connect();
        }
    } else if (event_base == WIFI_EVENT && event_id == WIFI_EVENT_STA_DISCONNECTED) {
        runtime_status_t st;
        app_state_get_status(&st);
        if (st.wifi_ap_mode) {
            return;
        }
        if (s_retry_count < MAX_STA_RETRIES) {
            s_retry_count++;
            ESP_LOGW(TAG, "STA disconnected, retry %u/%u", (unsigned)s_retry_count, MAX_STA_RETRIES);
            app_state_set_wifi_status(false, false, 0, "0.0.0.0", s_ap_ssid);
            esp_wifi_connect();
        } else {
            ESP_LOGE(TAG, "STA retries exhausted; falling back to SoftAP provisioning");
            start_ap_provisioning_mode();
        }
    } else if (event_base == IP_EVENT && event_id == IP_EVENT_STA_GOT_IP) {
        ip_event_got_ip_t *ev = (ip_event_got_ip_t *)event_data;
        char ip_buf[16];
        snprintf(ip_buf, sizeof(ip_buf), IPSTR, IP2STR(&ev->ip_info.ip));

        wifi_ap_record_t ap_info;
        int8_t rssi = 0;
        if (esp_wifi_sta_get_ap_info(&ap_info) == ESP_OK) {
            rssi = ap_info.rssi;
        }

        s_retry_count = 0u;
        s_dns_running = false;
        app_state_set_wifi_status(false, true, rssi, ip_buf, s_ap_ssid);
        app_state_set_overlay(CLOCK_OVERLAY_NONE, 0u, false);
        ESP_LOGI(TAG, "Connected to WiFi! IP=%s RSSI=%d dBm", ip_buf, (int)rssi);

        start_mdns_once();
        ntp_service_start();
    }
}

esp_err_t wifi_manager_start(bool force_ap)
{
    uint8_t mac[6] = {0};
    ESP_ERROR_CHECK(esp_read_mac(mac, ESP_MAC_WIFI_SOFTAP));
#ifdef CONFIG_GUILD16_AP_SSID_PREFIX
    const char *prefix = CONFIG_GUILD16_AP_SSID_PREFIX;
#else
    const char *prefix = "GUILD16-";
#endif
    snprintf(s_ap_ssid, sizeof(s_ap_ssid), "%s%02X%02X", prefix, mac[4], mac[5]);

    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    s_sta_netif = esp_netif_create_default_wifi_sta();
    s_ap_netif = esp_netif_create_default_wifi_ap();
    (void)s_sta_netif;
    (void)s_ap_netif;

    wifi_init_config_t init_cfg = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&init_cfg));

    ESP_ERROR_CHECK(esp_event_handler_instance_register(
        WIFI_EVENT, ESP_EVENT_ANY_ID, &wifi_event_handler, NULL, NULL));
    ESP_ERROR_CHECK(esp_event_handler_instance_register(
        IP_EVENT, IP_EVENT_STA_GOT_IP, &wifi_event_handler, NULL, NULL));

    wifi_creds_t creds;
    app_state_get_wifi_creds(&creds);

    if (force_ap || !creds.configured) {
        ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_APSTA));
        ESP_ERROR_CHECK(esp_wifi_start());
        start_ap_provisioning_mode();
        return ESP_OK;
    }

    wifi_config_t sta_cfg;
    memset(&sta_cfg, 0, sizeof(sta_cfg));
    strncpy((char *)sta_cfg.sta.ssid, creds.ssid, sizeof(sta_cfg.sta.ssid) - 1u);
    strncpy((char *)sta_cfg.sta.password, creds.password, sizeof(sta_cfg.sta.password) - 1u);
    sta_cfg.sta.threshold.authmode = (creds.password[0] != '\0') ? WIFI_AUTH_WPA2_PSK : WIFI_AUTH_OPEN;

    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA, &sta_cfg));
    ESP_ERROR_CHECK(esp_wifi_start());
    return ESP_OK;
}

esp_err_t wifi_manager_scan(wifi_scan_item_t *out_items, size_t max_items, size_t *out_count)
{
    if (!out_items || !out_count || max_items == 0u) {
        return ESP_ERR_INVALID_ARG;
    }
    *out_count = 0u;

    wifi_scan_config_t scan_cfg = {
        .ssid = NULL,
        .bssid = NULL,
        .channel = 0,
        .show_hidden = false,
    };

    esp_err_t err = esp_wifi_scan_start(&scan_cfg, true);
    if (err != ESP_OK) {
        return err;
    }

    uint16_t ap_num = 0;
    ESP_ERROR_CHECK(esp_wifi_scan_get_ap_num(&ap_num));
    if (ap_num == 0u) {
        return ESP_OK;
    }
    if (ap_num > max_items) {
        ap_num = (uint16_t)max_items;
    }

    wifi_ap_record_t *recs = calloc(ap_num, sizeof(wifi_ap_record_t));
    if (!recs) {
        return ESP_ERR_NO_MEM;
    }
    err = esp_wifi_scan_get_ap_records(&ap_num, recs);
    if (err == ESP_OK) {
        size_t w = 0u;
        for (uint16_t i = 0; i < ap_num; ++i) {
            if (recs[i].ssid[0] == '\0') {
                continue;
            }
            strncpy(out_items[w].ssid, (const char *)recs[i].ssid, sizeof(out_items[w].ssid) - 1u);
            out_items[w].ssid[sizeof(out_items[w].ssid) - 1u] = '\0';
            out_items[w].rssi = recs[i].rssi;
            out_items[w].authmode = (uint8_t)recs[i].authmode;
            w++;
        }
        *out_count = w;
    }
    free(recs);
    return err;
}

static void delayed_reboot_task(void *arg)
{
    (void)arg;
    vTaskDelay(pdMS_TO_TICKS(1200));
    esp_restart();
}

esp_err_t wifi_manager_provision_and_reboot(const char *ssid, const char *password)
{
    esp_err_t err = app_state_save_wifi_creds(ssid, password);
    if (err != ESP_OK) {
        return err;
    }
    app_state_clear_boot_counter();
    xTaskCreate(delayed_reboot_task, "reboot_tmr", 2048, NULL, 5, NULL);
    return ESP_OK;
}

esp_err_t wifi_manager_factory_reset_and_reboot(void)
{
    esp_err_t err = app_state_clear_wifi_creds();
    if (err != ESP_OK) {
        return err;
    }
    xTaskCreate(delayed_reboot_task, "reboot_tmr", 2048, NULL, 5, NULL);
    return ESP_OK;
}
