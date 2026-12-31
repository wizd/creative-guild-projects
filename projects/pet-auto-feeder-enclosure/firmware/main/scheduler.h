#ifndef SCHEDULER_H
#define SCHEDULER_H

#include "esp_err.h"
#include "feeder_types.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef void (*scheduler_trigger_cb_t)(uint8_t schedule_id, uint8_t portions);

esp_err_t scheduler_init(scheduler_trigger_cb_t cb);
size_t    scheduler_list(feed_schedule_t out[FEEDER_MAX_SCHEDULES]);
esp_err_t scheduler_upsert(const feed_schedule_t *sched, uint8_t *out_id);
esp_err_t scheduler_delete(uint8_t id);

/* Evaluates current local time against schedules; returns schedule_id fired or 0 */
uint8_t   scheduler_tick(const struct tm *now_tm);

/* Computes the soonest upcoming enabled schedule from now_tm */
void      scheduler_get_next(const struct tm *now_tm, next_schedule_info_t *out);

#ifdef __cplusplus
}
#endif

#endif /* SCHEDULER_H */
