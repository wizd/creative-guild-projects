#include "wifi_mgr.h"
#include "board_pins.h"

#include <stdio.h>
#include <string.h>

#ifdef GROW02_HOST_TEST
#include "esp_mocks.h"

bool wifi_mgr_init(const garden_config_t *cfg, bool force_ap) {
    (void)cfg;
    (void)force_ap;
    return true;
}

bool wifi_mgr_connect_sta(const char *ssid, const char *pass, uint32_t timeout_ms) {
    (void)pass;
    (void)timeout_ms;
    return (ssid && ssid[0] != '\0');
}

bool wifi_mgr_start_softap(void) { return true; }
void wifi_mgr_stop(void) {}

void wifi_mgr_get_status(system_telemetry_t *tel) {
    if (!tel) return;
    tel->wifi_connected = true;
    tel->ap_mode = false;
    tel->wifi_rssi = -56;
    snprintf(tel->ip_str, sizeof(tel->ip_str), "192.168.1.42");
}

size_t wifi_mgr_scan(wifi_ap_item_t *out, size_t max_items) {
    if (!out || max_items == 0) return 0;
    const wifi_ap_item_t demo[3] = {
        { .ssid = "GardenNet-2.4G", .rssi = -54, .authmode = 3 },
        { .ssid = "MakerGuild-Lab", .rssi = -67, .authmode = 3 },
        { .ssid = "SolarGateway",   .rssi = -78, .authmode = 4 }
    };
    size_t n = (max_items < 3) ? max_items : 3;
    memcpy(out, demo, n * sizeof(wifi_ap_item_t));
    return n;
}

#else

#include "esp_event.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_netif.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/event_groups.h"
#include "mdns.h"

static const char *TAG = "wifi_mgr";
static EventGroupHandle_t s_wifi_ev = NULL;
static esp_netif_t *s_sta_netif = NULL;
static esp_netif_t *s_ap_netif = NULL;
static bool s_inited = false;
static bool s_connected = false;
static bool s_ap_mode = false;
static int s_retry_count = 0;
static char s_ip_str[16] = "0.0.0.0";

#define WIFI_CONNECTED_BIT BIT0
#define WIFI_FAIL_BIT      BIT1
#define MAX_STA_RETRIES    5

static void start_mdns_service(void) {
    if (mdns_init() == ESP_OK) {
        mdns_hostname_set(CONFIG_GROW02_MDNS_HOSTNAME);
        mdns_instance_name_set("GROW-02 Remote Garden Waterer");
        mdns_service_add(NULL, "_http", "_tcp", 80, NULL, 0);
        ESP_LOGI(TAG, "mDNS started: http://%s.local", CONFIG_GROW02_MDNS_HOSTNAME);
    }
}

static void wifi_event_handler(void *arg, esp_event_base_t base, int32_t id, void *data) {
    (void)arg;
    if (base == WIFI_EVENT && id == WIFI_EVENT_STA_START) {
        esp_wifi_connect();
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) {
        s_connected = false;
        if (s_retry_count < MAX_STA_RETRIES) {
            s_retry_count++;
            esp_wifi_connect();
        } else if (s_wifi_ev) {
            xEventGroupSetBits(s_wifi_ev, WIFI_FAIL_BIT);
        }
    } else if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
        ip_event_got_ip_t *ev = (ip_event_got_ip_t *)data;
        snprintf(s_ip_str, sizeof(s_ip_str), IPSTR, IP2STR(&ev->ip_info.ip));
        s_retry_count = 0;
        s_connected = true;
        s_ap_mode = false;
        ESP_LOGI(TAG, "Connected STA IP: %s", s_ip_str);
        if (s_wifi_ev) xEventGroupSetBits(s_wifi_ev, WIFI_CONNECTED_BIT);
        start_mdns_service();
    }
}

static bool ensure_netif_and_wifi(void) {
    if (s_inited) return true;
    ESP_ERROR_CHECK(esp_netif_init());
    esp_err_t err = esp_event_loop_create_default();
    if (err != ESP_OK && err != ESP_ERR_INVALID_STATE) return false;

    s_sta_netif = esp_netif_create_default_wifi_sta();
    s_ap_netif = esp_netif_create_default_wifi_ap();
    s_wifi_ev = xEventGroupCreate();

    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    if (esp_wifi_init(&cfg) != ESP_OK) return false;

    esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, &wifi_event_handler, NULL);
    esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, &wifi_event_handler, NULL);
    s_inited = true;
    return true;
}

bool wifi_mgr_start_softap(void) {
    if (!ensure_netif_and_wifi()) return false;
    uint8_t mac[6] = {0};
    esp_read_mac(mac, ESP_MAC_WIFI_SOFTAP);

    wifi_config_t ap_cfg = {0};
    snprintf((char *)ap_cfg.ap.ssid, sizeof(ap_cfg.ap.ssid), "%s-%02X%02X",
             CONFIG_GROW02_AP_SSID_PREFIX, mac[4], mac[5]);
    ap_cfg.ap.ssid_len = (uint8_t)strlen((char *)ap_cfg.ap.ssid);
    ap_cfg.ap.channel = 6;
    ap_cfg.ap.max_connection = 4;
    ap_cfg.ap.authmode = WIFI_AUTH_OPEN; /* Captive portal provisioning AP */

    esp_wifi_stop();
    esp_wifi_set_mode(WIFI_MODE_APSTA);
    esp_wifi_set_config(WIFI_IF_AP, &ap_cfg);
    if (esp_wifi_start() != ESP_OK) return false;

    s_ap_mode = true;
    s_connected = false;
    snprintf(s_ip_str, sizeof(s_ip_str), "192.168.4.1");
    ESP_LOGI(TAG, "Provisioning SoftAP active: SSID=%s IP=192.168.4.1", (char *)ap_cfg.ap.ssid);
    return true;
}

bool wifi_mgr_connect_sta(const char *ssid, const char *pass, uint32_t timeout_ms) {
    if (!ssid || ssid[0] == '\0') return false;
    if (!ensure_netif_and_wifi()) return false;

    wifi_config_t sta_cfg = {0};
    snprintf((char *)sta_cfg.sta.ssid, sizeof(sta_cfg.sta.ssid), "%s", ssid);
    if (pass) {
        snprintf((char *)sta_cfg.sta.password, sizeof(sta_cfg.sta.password), "%s", pass);
    }
    sta_cfg.sta.threshold.authmode = (pass && pass[0] != '\0') ? WIFI_AUTH_WPA2_PSK : WIFI_AUTH_OPEN;

    s_retry_count = 0;
    xEventGroupClearBits(s_wifi_ev, WIFI_CONNECTED_BIT | WIFI_FAIL_BIT);

    esp_wifi_stop();
    esp_wifi_set_mode(WIFI_MODE_STA);
    esp_wifi_set_config(WIFI_IF_STA, &sta_cfg);
    esp_wifi_set_ps(WIFI_PS_MIN_MODEM);
    if (esp_wifi_start() != ESP_OK) return false;

    EventBits_t bits = xEventGroupWaitBits(s_wifi_ev, WIFI_CONNECTED_BIT | WIFI_FAIL_BIT,
                                           pdFALSE, pdFALSE, pdMS_TO_TICKS(timeout_ms));
    return (bits & WIFI_CONNECTED_BIT) != 0;
}

bool wifi_mgr_init(const garden_config_t *cfg, bool force_ap) {
    if (!ensure_netif_and_wifi()) return false;
    if (force_ap || !cfg || cfg->wifi_ssid[0] == '\0') {
        return wifi_mgr_start_softap();
    }
    if (wifi_mgr_connect_sta(cfg->wifi_ssid, cfg->wifi_pass, 15000)) {
        return true;
    }
    ESP_LOGW(TAG, "STA connection failed, falling back to SoftAP provisioning");
    return wifi_mgr_start_softap();
}

void wifi_mgr_stop(void) {
    if (!s_inited) return;
    esp_wifi_stop();
    s_connected = false;
    s_ap_mode = false;
}

void wifi_mgr_get_status(system_telemetry_t *tel) {
    if (!tel) return;
    tel->wifi_connected = s_connected;
    tel->ap_mode = s_ap_mode;
    snprintf(tel->ip_str, sizeof(tel->ip_str), "%s", s_ip_str);
    if (s_connected) {
        wifi_ap_record_t rec = {0};
        if (esp_wifi_sta_get_ap_info(&rec) == ESP_OK) {
            tel->wifi_rssi = rec.rssi;
        }
    } else {
        tel->wifi_rssi = 0;
    }
}

size_t wifi_mgr_scan(wifi_ap_item_t *out, size_t max_items) {
    if (!out || max_items == 0 || !s_inited) return 0;
    wifi_scan_config_t sc = { .show_hidden = false };
    if (esp_wifi_scan_start(&sc, true) != ESP_OK) return 0;

    uint16_t ap_num = (uint16_t)max_items;
    wifi_ap_record_t recs[16];
    if (ap_num > 16) ap_num = 16;
    if (esp_wifi_scan_get_ap_records(&ap_num, recs) != ESP_OK) return 0;

    for (uint16_t i = 0; i < ap_num; i++) {
        snprintf(out[i].ssid, sizeof(out[i].ssid), "%s", (const char *)recs[i].ssid);
        out[i].rssi = recs[i].rssi;
        out[i].authmode = (uint8_t)recs[i].authmode;
    }
    return ap_num;
}
#endif
