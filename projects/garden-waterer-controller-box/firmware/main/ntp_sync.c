#include "ntp_sync.h"

#include <stdlib.h>
#include <time.h>

#ifdef GROW02_HOST_TEST
#include "esp_mocks.h"
static int64_t s_last_sync_epoch = 0;

void ntp_sync_apply_timezone(const char *tz) {
    if (tz && tz[0] != '\0') {
        setenv("TZ", tz, 1);
        tzset();
    }
}

bool ntp_sync_start_and_wait(const garden_config_t *cfg, uint32_t timeout_ms) {
    (void)timeout_ms;
    if (cfg) ntp_sync_apply_timezone(cfg->tz);
    s_last_sync_epoch = ntp_sync_get_epoch();
    return s_last_sync_epoch >= GROW02_MIN_VALID_EPOCH;
}

bool ntp_sync_is_time_valid(void) {
    return ntp_sync_get_epoch() >= GROW02_MIN_VALID_EPOCH;
}

int64_t ntp_sync_get_epoch(void) {
    return mock_get_epoch();
}

bool ntp_sync_needs_resync(uint32_t sync_interval_sec) {
    int64_t now = ntp_sync_get_epoch();
    if (now < GROW02_MIN_VALID_EPOCH) return true;
    return (now - s_last_sync_epoch) >= (int64_t)sync_interval_sec;
}

#else

#include "esp_attr.h"
#include "esp_log.h"
#include "esp_netif_sntp.h"
#include "esp_sntp.h"

static const char *TAG = "ntp_sync";
/* Persisted in RTC slow memory across deep-sleep cycles */
RTC_DATA_ATTR static int64_t s_rtc_last_sync_epoch = 0;

void ntp_sync_apply_timezone(const char *tz) {
    if (tz && tz[0] != '\0') {
        setenv("TZ", tz, 1);
        tzset();
    }
}

bool ntp_sync_start_and_wait(const garden_config_t *cfg, uint32_t timeout_ms) {
    if (!cfg) return false;
    ntp_sync_apply_timezone(cfg->tz);

    esp_sntp_config_t sntp_cfg = ESP_NETIF_SNTP_DEFAULT_CONFIG_MULTIPLE(
        2, ESP_SNTP_SERVER_LIST(cfg->ntp_primary, cfg->ntp_secondary));
    sntp_cfg.start = true;
    sntp_cfg.smooth_sync = false;

    esp_netif_sntp_deinit();
    if (esp_netif_sntp_init(&sntp_cfg) != ESP_OK) {
        ESP_LOGW(TAG, "esp_netif_sntp_init failed");
        return false;
    }

    esp_err_t err = esp_netif_sntp_sync_wait(pdMS_TO_TICKS(timeout_ms));
    if (err == ESP_OK && ntp_sync_is_time_valid()) {
        s_rtc_last_sync_epoch = ntp_sync_get_epoch();
        ESP_LOGI(TAG, "SNTP synced, epoch=%lld", (long long)s_rtc_last_sync_epoch);
        return true;
    }
    ESP_LOGW(TAG, "SNTP sync timed out (%s)", esp_err_to_name(err));
    return false;
}

bool ntp_sync_is_time_valid(void) {
    return ntp_sync_get_epoch() >= GROW02_MIN_VALID_EPOCH;
}

int64_t ntp_sync_get_epoch(void) {
    return (int64_t)time(NULL);
}

bool ntp_sync_needs_resync(uint32_t sync_interval_sec) {
    int64_t now = ntp_sync_get_epoch();
    if (now < GROW02_MIN_VALID_EPOCH) return true;
    if (s_rtc_last_sync_epoch == 0) return true;
    return (now - s_rtc_last_sync_epoch) >= (int64_t)sync_interval_sec;
}
#endif
