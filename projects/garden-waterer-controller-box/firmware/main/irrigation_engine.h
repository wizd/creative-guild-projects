#pragma once

#include <stdbool.h>
#include <stdint.h>
#include "garden_types.h"
#include "history_log.h"
#include "soil_sensor.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    garden_config_t cfg;
    zone_runtime_t zones[GROW02_MAX_ZONES];
    system_telemetry_t telemetry;
    history_ring_t history;
} irrigation_ctx_t;

void irrigation_init(irrigation_ctx_t *ctx);
void irrigation_apply_sensor_readings(irrigation_ctx_t *ctx,
                                      const soil_reading_t readings[GROW02_MAX_ZONES],
                                      uint16_t vbat_mv, uint8_t vbat_pct,
                                      bool rain_detected);

/* Periodic 1-second tick: checks active valve durations, hysteresis, schedules, thresholds, queue */
void irrigation_tick(irrigation_ctx_t *ctx, int64_t now_epoch, uint32_t uptime_sec);

/* Manual controls */
bool irrigation_manual_valve(irrigation_ctx_t *ctx, uint8_t zone_idx, bool open,
                             uint16_t duration_sec, int64_t now_epoch, uint32_t uptime_sec);
void irrigation_stop_all(irrigation_ctx_t *ctx, history_result_t reason, int64_t now_epoch);

/* Mode switch */
void irrigation_set_mode(irrigation_ctx_t *ctx, garden_mode_t mode, int64_t now_epoch);

/* Helper queries */
bool irrigation_any_active_or_queued(const irrigation_ctx_t *ctx);
uint32_t irrigation_seconds_until_next_schedule(const irrigation_ctx_t *ctx, int64_t now_epoch);

#ifdef __cplusplus
}
#endif
