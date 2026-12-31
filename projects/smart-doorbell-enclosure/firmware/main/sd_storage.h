#ifndef SD_STORAGE_H
#define SD_STORAGE_H

#include "esp_err.h"
#include "visitor_log.h"
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    bool     mounted;
    uint64_t total_mb;
    uint64_t free_mb;
    size_t   event_count;
} sd_storage_stats_t;

/** Mount onboard MicroSD card in 1-bit SDMMC mode (GPIO14/15/2) and load visitor index. */
esp_err_t sd_storage_init(void);

/** Query current SD mount status, capacity, and visitor record count. */
void sd_storage_get_stats(sd_storage_stats_t *out);

/**
 * Save a JPEG visitor snapshot to /sdcard/events/evt_<id>.jpg, evicting oldest
 * records if max count or byte quota is exceeded, and append to index.jsonl.
 */
esp_err_t sd_storage_save_event(visitor_event_type_t type,
                                const uint8_t *jpeg_buf,
                                size_t jpeg_len,
                                const char *note,
                                visitor_record_t *out_record);

/** Mark an existing event as notified=true in index.jsonl. */
esp_err_t sd_storage_mark_notified(const char *event_id);

/** List visitor records (newest first). Returns number of records written into `out_records`. */
size_t sd_storage_list_events(visitor_record_t *out_records, size_t offset, size_t limit);

/** Resolve safe absolute path for a visitor photo. Returns ESP_OK if ID is valid and file exists. */
esp_err_t sd_storage_get_photo_path(const char *event_id, char *path_out, size_t path_cap);

/** Delete a visitor record and its JPEG file from SD card. */
esp_err_t sd_storage_delete_event(const char *event_id);

#ifdef __cplusplus
}
#endif

#endif /* SD_STORAGE_H */
