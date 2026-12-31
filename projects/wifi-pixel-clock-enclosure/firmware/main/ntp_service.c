#include "ntp_service.h"

#include "app_state.h"
#include "esp_log.h"
#include "esp_netif_sntp.h"
#include "esp_sntp.h"

#include <stdlib.h>
#include <string.h>
#include <sys/time.h>
#include <time.h>

static const char *TAG = "ntp_svc";

static bool s_started = false;
static char s_active_server[CLOCK_NTP_MAX_LEN] = "ntp.aliyun.com";

static void sntp_sync_cb(struct timeval *tv)
{
    (void)tv;
    app_state_set_ntp_synced(true);
    clock_time_t now;
    ntp_service_get_time(&now);
    ESP_LOGI(TAG, "NTP time synchronized: %02u:%02u:%02u (M%02u/D%02u)",
             (unsigned)now.hour, (unsigned)now.minute, (unsigned)now.second,
             (unsigned)now.month, (unsigned)now.day);
}

static void apply_tz(const char *tz_posix)
{
    if (!tz_posix || tz_posix[0] == '\0') {
        tz_posix = "CST-8";
    }
    setenv("TZ", tz_posix, 1);
    tzset();
}

esp_err_t ntp_service_start(void)
{
    clock_config_t cfg;
    app_state_get_config(&cfg);
    apply_tz(cfg.tz_posix);

    if (s_started) {
        ntp_service_force_sync();
        return ESP_OK;
    }

    strncpy(s_active_server, cfg.ntp_server, sizeof(s_active_server) - 1u);
    s_active_server[sizeof(s_active_server) - 1u] = '\0';

    esp_sntp_config_t sntp_cfg = ESP_NETIF_SNTP_DEFAULT_CONFIG_MULTIPLE(
        3,
        ESP_SNTP_SERVER_LIST(s_active_server, "cn.pool.ntp.org", "pool.ntp.org")
    );
    sntp_cfg.sync_cb = sntp_sync_cb;

    esp_err_t err = esp_netif_sntp_init(&sntp_cfg);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "esp_netif_sntp_init failed: %s", esp_err_to_name(err));
        return err;
    }
    s_started = true;
    ESP_LOGI(TAG, "SNTP started (primary=%s, tz=%s)", s_active_server, cfg.tz_posix);
    return ESP_OK;
}

void ntp_service_apply_config(const clock_config_t *cfg)
{
    if (!cfg) {
        return;
    }
    apply_tz(cfg->tz_posix);

    if (s_started && strcmp(s_active_server, cfg->ntp_server) != 0) {
        strncpy(s_active_server, cfg->ntp_server, sizeof(s_active_server) - 1u);
        s_active_server[sizeof(s_active_server) - 1u] = '\0';
        esp_sntp_setservername(0, s_active_server);
        esp_sntp_restart();
        ESP_LOGI(TAG, "Updated NTP server -> %s", s_active_server);
    }
}

void ntp_service_force_sync(void)
{
    if (!s_started) {
        (void)ntp_service_start();
        return;
    }
    esp_sntp_restart();
    ESP_LOGI(TAG, "Manual NTP resync requested");
}

void ntp_service_get_time(clock_time_t *out_time)
{
    if (!out_time) {
        return;
    }
    struct timeval tv;
    gettimeofday(&tv, NULL);
    struct tm tm_now;
    localtime_r(&tv.tv_sec, &tm_now);

    out_time->hour = (uint8_t)tm_now.tm_hour;
    out_time->minute = (uint8_t)tm_now.tm_min;
    out_time->second = (uint8_t)tm_now.tm_sec;
    out_time->millis = (uint16_t)(tv.tv_usec / 1000);
    out_time->month = (uint8_t)(tm_now.tm_mon + 1);
    out_time->day = (uint8_t)tm_now.tm_mday;
    out_time->weekday = (uint8_t)tm_now.tm_wday;
    /* Year >= 2024 indicates valid wall-clock time */
    out_time->time_valid = (tm_now.tm_year + 1900 >= 2024);
}
