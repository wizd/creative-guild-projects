#ifndef FEED_ENGINE_H
#define FEED_ENGINE_H

#include "esp_err.h"
#include "feeder_types.h"

#ifdef __cplusplus
extern "C" {
#endif

esp_err_t feed_engine_init(const feeder_settings_t *initial_cfg);
void      feed_engine_get_settings(feeder_settings_t *out);
esp_err_t feed_engine_update_settings(const feeder_settings_t *new_cfg);

/* Executes a synchronized dispense cycle, updates feed log, and returns outcome */
feed_result_t feed_engine_dispense(uint8_t portions,
                                   feed_source_t source,
                                   uint8_t schedule_id,
                                   feed_log_entry_t *out_entry);

#ifdef __cplusplus
}
#endif

#endif /* FEED_ENGINE_H */
