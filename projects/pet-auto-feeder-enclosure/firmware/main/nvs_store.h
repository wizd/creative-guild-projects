#ifndef NVS_STORE_H
#define NVS_STORE_H

#include "esp_err.h"
#include "feeder_types.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    uint32_t         magic;
    uint16_t         version;
    uint16_t         count;
    uint32_t         next_seq;
    uint16_t         head;
    uint16_t         reserved;
    feed_log_entry_t entries[FEEDER_MAX_LOGS];
} feed_log_blob_t;

esp_err_t nvs_store_init(void);

esp_err_t nvs_store_load_settings(feeder_settings_t *out);
esp_err_t nvs_store_save_settings(const feeder_settings_t *cfg);
void      nvs_store_sanitize_settings(feeder_settings_t *cfg);

esp_err_t nvs_store_load_wifi(wifi_creds_t *out);
esp_err_t nvs_store_save_wifi(const wifi_creds_t *creds);
esp_err_t nvs_store_clear_wifi(void);

esp_err_t nvs_store_load_schedules(feed_schedule_t out[FEEDER_MAX_SCHEDULES], size_t *out_count);
esp_err_t nvs_store_save_schedules(const feed_schedule_t list[FEEDER_MAX_SCHEDULES], size_t count);

esp_err_t nvs_store_load_logs(feed_log_blob_t *out);
esp_err_t nvs_store_save_logs(const feed_log_blob_t *blob);
esp_err_t nvs_store_clear_logs(void);

#ifdef __cplusplus
}
#endif

#endif /* NVS_STORE_H */
