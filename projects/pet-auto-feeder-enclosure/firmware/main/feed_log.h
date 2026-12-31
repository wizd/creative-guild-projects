#ifndef FEED_LOG_H
#define FEED_LOG_H

#include "esp_err.h"
#include "feeder_types.h"

#ifdef __cplusplus
extern "C" {
#endif

esp_err_t feed_log_init(void);
esp_err_t feed_log_append(int64_t timestamp,
                          feed_source_t source,
                          uint8_t schedule_id,
                          uint8_t portions,
                          uint16_t grams_est,
                          uint16_t open_ms,
                          bool food_low,
                          feed_result_t result,
                          feed_log_entry_t *out_entry);

/* Returns entries newest-first into caller buffer. */
size_t    feed_log_list(feed_log_entry_t *out_buf, size_t max_entries);
void      feed_log_compute_stats(int64_t now_unix, feed_stats_t *out);
esp_err_t feed_log_clear(void);

/* Formats up to max_entries newest-first as CSV into buf. Returns bytes written (excl. NUL). */
size_t    feed_log_format_csv(char *buf, size_t buf_size, size_t max_entries);

#ifdef __cplusplus
}
#endif

#endif /* FEED_LOG_H */
