#include "wifi_portal.h"
#include "esp_http_server.h"
#include "esp_log.h"
#include "esp_netif.h"
#include "esp_sntp.h"
#include "esp_wifi.h"
#include "nvs_flash.h"
#include <string.h>
#include <time.h>

static const char *TAG = "qc_portal";

bool qc_wifi_ntp_sync_and_update_rtc(const char *ssid, const char *pass, const char *ntp_host, const char *tz_posix) {
    if (!ssid || ssid[0] == '\0') return false;
    ESP_LOGI(TAG, "Starting WiFi NTP sync to %s", ntp_host ? ntp_host : "pool.ntp.org");
    setenv("TZ", tz_posix && tz_posix[0] ? tz_posix : "CST-8", 1);
    tzset();

    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    esp_wifi_init(&cfg);
    esp_wifi_set_mode(WIFI_MODE_STA);
    wifi_config_t sta = {0};
    strncpy((char *)sta.sta.ssid, ssid, sizeof(sta.sta.ssid) - 1);
    if (pass) strncpy((char *)sta.sta.password, pass, sizeof(sta.sta.password) - 1);
    esp_wifi_set_config(WIFI_IF_STA, &sta);
    esp_wifi_start();
    esp_wifi_connect();

    esp_sntp_setoperatingmode(ESP_SNTP_OPMODE_POLL);
    esp_sntp_setservername(0, ntp_host && ntp_host[0] ? ntp_host : "pool.ntp.org");
    esp_sntp_init();

    bool synced = false;
    for (int i = 0; i < 40; ++i) {
        time_t now = 0;
        time(&now);
        if (now > 1700000000) {
            struct tm tm_now;
            localtime_r(&now, &tm_now);
            qc_datetime_t dt = {
                .year = (uint16_t)(tm_now.tm_year + 1900),
                .month = (uint8_t)(tm_now.tm_mon + 1),
                .day = (uint8_t)tm_now.tm_mday,
                .hour = (uint8_t)tm_now.tm_hour,
                .minute = (uint8_t)tm_now.tm_min,
                .second = (uint8_t)tm_now.tm_sec,
            };
            qc_rtc_set_time(&dt);
            synced = true;
            break;
        }
        vTaskDelay(pdMS_TO_TICKS(250));
    }
    esp_sntp_stop();
    esp_wifi_disconnect();
    esp_wifi_stop();
    return synced;
}

static esp_err_t captive_redirect_handler(httpd_req_t *req) {
    httpd_resp_set_status(req, "302 Found");
    httpd_resp_set_hdr(req, "Location", "http://192.168.4.1/");
    return httpd_resp_send(req, NULL, 0);
}

static esp_err_t status_get_handler(httpd_req_t *req) {
    const char *json = "{\"device\":\"QuoteClock\",\"firmware\":\"2.0.0\",\"mode\":\"captive_ap\"}";
    httpd_resp_set_type(req, "application/json");
    return httpd_resp_send(req, json, HTTPD_RESP_USE_STRLEN);
}

int qc_portal_start_captive_ap(void) {
    esp_netif_create_default_wifi_ap();
    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    esp_wifi_init(&cfg);
    wifi_config_t ap = {
        .ap = {
            .ssid = "QuoteClock-Setup",
            .ssid_len = 16,
            .channel = 1,
            .max_connection = 4,
            .authmode = WIFI_AUTH_OPEN,
        },
    };
    esp_wifi_set_mode(WIFI_MODE_AP);
    esp_wifi_set_config(WIFI_IF_AP, &ap);
    esp_wifi_start();

    httpd_config_t http_cfg = HTTPD_DEFAULT_CONFIG();
    httpd_handle_t server = NULL;
    if (httpd_start(&server, &http_cfg) != ESP_OK) return -1;

    static const httpd_uri_t u_status = {.uri = "/api/status", .method = HTTP_GET, .handler = status_get_handler};
    static const httpd_uri_t u_204    = {.uri = "/generate_204", .method = HTTP_GET, .handler = captive_redirect_handler};
    static const httpd_uri_t u_ios    = {.uri = "/hotspot-detect.html", .method = HTTP_GET, .handler = captive_redirect_handler};
    httpd_register_uri_handler(server, &u_status);
    httpd_register_uri_handler(server, &u_204);
    httpd_register_uri_handler(server, &u_ios);

    ESP_LOGI(TAG, "Captive Portal AP active at http://192.168.4.1/");
    return 0;
}
