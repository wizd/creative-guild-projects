#include "irrigation_engine.h"
#include "config_store.h"
#include "valve_ctrl.h"

#include <stdio.h>
#include <string.h>
#include <time.h>

static int64_t make_sched_key(const struct tm *lt) {
    return (int64_t)(lt->tm_year + 1900) * 100000000ll +
           (int64_t)(lt->tm_mon + 1) * 1000000ll +
           (int64_t)lt->tm_mday * 10000ll +
           (int64_t)lt->tm_hour * 100ll +
           (int64_t)lt->tm_min;
}

static bool get_local_tm(int64_t epoch, struct tm *out) {
    if (epoch < GROW02_MIN_VALID_EPOCH || !out) return false;
    time_t t = (time_t)epoch;
    return localtime_r(&t, out) != NULL;
}

static void record_event(irrigation_ctx_t *ctx, uint8_t zone_idx, trigger_source_t trig,
                         history_result_t res, uint16_t dur, uint8_t m_before,
                         uint8_t m_after, int64_t now_epoch) {
    history_entry_t e;
    memset(&e, 0, sizeof(e));
    e.timestamp = now_epoch;
    e.zone_id = (uint8_t)(zone_idx + 1);
    e.trigger = (uint8_t)trig;
    e.result = (uint8_t)res;
    e.duration_sec = dur;
    e.moisture_before = m_before;
    e.moisture_after = m_after;
    e.vbat_mv = ctx->telemetry.vbat_mv;
    history_log_append(&ctx->history, &e);
}

static uint8_t count_open_zones(const irrigation_ctx_t *ctx) {
    uint8_t n = 0;
    for (int i = 0; i < GROW02_MAX_ZONES; i++) {
        if (ctx->zones[i].valve_open) n++;
    }
    return n;
}

static void close_zone_internal(irrigation_ctx_t *ctx, uint8_t idx, history_result_t res,
                                int64_t now_epoch, uint32_t uptime_sec) {
    zone_runtime_t *rt = &ctx->zones[idx];
    if (!rt->valve_open) return;

    uint16_t elapsed = 0;
    if (uptime_sec >= rt->open_since_uptime) {
        uint32_t diff = uptime_sec - rt->open_since_uptime;
        elapsed = (diff > 65535u) ? 65535u : (uint16_t)diff;
    }

    valve_ctrl_set(idx, false);
    rt->valve_open = false;
    rt->remaining_sec = 0;
    rt->last_watered_epoch = now_epoch;
    rt->last_watered_uptime = uptime_sec;

    record_event(ctx, idx, rt->active_trigger, res, elapsed,
                 rt->moisture_at_start, rt->moisture_pct, now_epoch);

    rt->active_trigger = TRIG_NONE;
    rt->target_duration_sec = 0;
}

static bool open_zone_now(irrigation_ctx_t *ctx, uint8_t idx, trigger_source_t trig,
                          uint16_t duration_sec, int64_t now_epoch, uint32_t uptime_sec) {
    zone_config_t *zc = &ctx->cfg.zones[idx];
    zone_runtime_t *rt = &ctx->zones[idx];

    if (duration_sec < 10) duration_sec = 10;
    if (duration_sec > zc->max_run_sec) duration_sec = zc->max_run_sec;

    if (!valve_ctrl_set(idx, true)) return false;

    rt->valve_open = true;
    rt->queued = false;
    rt->active_trigger = trig;
    rt->queued_trigger = TRIG_NONE;
    rt->queued_duration_sec = 0;
    rt->open_since_epoch = now_epoch;
    rt->open_since_uptime = uptime_sec;
    rt->target_duration_sec = duration_sec;
    rt->remaining_sec = duration_sec;
    rt->moisture_at_start = rt->moisture_pct;
    return true;
}

static bool enqueue_or_open_zone(irrigation_ctx_t *ctx, uint8_t idx, trigger_source_t trig,
                                 uint16_t duration_sec, int64_t now_epoch, uint32_t uptime_sec) {
    zone_runtime_t *rt = &ctx->zones[idx];
    if (rt->valve_open || rt->queued) return false;

    if (count_open_zones(ctx) < ctx->cfg.power.max_concurrent_valves) {
        return open_zone_now(ctx, idx, trig, duration_sec, now_epoch, uptime_sec);
    }

    rt->queued = true;
    rt->queued_trigger = trig;
    rt->queued_duration_sec = duration_sec;
    return true;
}

static bool is_in_cooldown(const irrigation_ctx_t *ctx, uint8_t idx,
                           int64_t now_epoch, uint32_t uptime_sec) {
    const zone_config_t *zc = &ctx->cfg.zones[idx];
    const zone_runtime_t *rt = &ctx->zones[idx];
    if (zc->cooldown_sec == 0) return false;

    if (now_epoch >= GROW02_MIN_VALID_EPOCH && rt->last_watered_epoch >= GROW02_MIN_VALID_EPOCH) {
        return (now_epoch - rt->last_watered_epoch) < (int64_t)zc->cooldown_sec;
    }
    if (rt->last_watered_uptime > 0 && uptime_sec >= rt->last_watered_uptime) {
        return (uptime_sec - rt->last_watered_uptime) < zc->cooldown_sec;
    }
    return false;
}

void irrigation_init(irrigation_ctx_t *ctx) {
    if (!ctx) return;
    memset(ctx, 0, sizeof(*ctx));
    config_store_load(&ctx->cfg);
    history_log_load(&ctx->history);
    valve_ctrl_init(ctx->cfg.power.valve_active_high);
    ctx->telemetry.vbat_mv = 12800;
    ctx->telemetry.vbat_pct = soil_sensor_vbat_to_pct(12800);
    snprintf(ctx->telemetry.wake_reason, sizeof(ctx->telemetry.wake_reason), "power_on");
}

void irrigation_apply_sensor_readings(irrigation_ctx_t *ctx,
                                      const soil_reading_t readings[GROW02_MAX_ZONES],
                                      uint16_t vbat_mv, uint8_t vbat_pct,
                                      bool rain_detected) {
    if (!ctx || !readings) return;
    for (int i = 0; i < GROW02_MAX_ZONES; i++) {
        ctx->zones[i].raw_mv = readings[i].raw_mv;
        ctx->zones[i].moisture_pct = readings[i].moisture_pct;
        ctx->zones[i].sensor_fault = readings[i].fault;
    }
    ctx->telemetry.vbat_mv = vbat_mv;
    ctx->telemetry.vbat_pct = vbat_pct;
    ctx->telemetry.rain_detected = rain_detected;
}

void irrigation_stop_all(irrigation_ctx_t *ctx, history_result_t reason, int64_t now_epoch) {
    if (!ctx) return;
    for (uint8_t i = 0; i < GROW02_MAX_ZONES; i++) {
        ctx->zones[i].queued = false;
        ctx->zones[i].queued_trigger = TRIG_NONE;
        ctx->zones[i].queued_duration_sec = 0;
        if (ctx->zones[i].valve_open) {
            close_zone_internal(ctx, i, reason, now_epoch, ctx->telemetry.uptime_sec);
        }
    }
    valve_ctrl_emergency_stop_all();
}

void irrigation_set_mode(irrigation_ctx_t *ctx, garden_mode_t mode, int64_t now_epoch) {
    if (!ctx) return;
    if (ctx->cfg.mode == mode) return;
    ctx->cfg.mode = mode;

    /* Switching to MANUAL cancels pending auto queue and auto-triggered valves */
    if (mode == GARDEN_MODE_MANUAL) {
        for (uint8_t i = 0; i < GROW02_MAX_ZONES; i++) {
            if (ctx->zones[i].queued && ctx->zones[i].queued_trigger != TRIG_MANUAL) {
                ctx->zones[i].queued = false;
                ctx->zones[i].queued_trigger = TRIG_NONE;
            }
            if (ctx->zones[i].valve_open && ctx->zones[i].active_trigger != TRIG_MANUAL) {
                close_zone_internal(ctx, i, HIST_STOPPED_MANUAL, now_epoch, ctx->telemetry.uptime_sec);
            }
        }
    }
    config_store_save(&ctx->cfg);
}

bool irrigation_manual_valve(irrigation_ctx_t *ctx, uint8_t zone_idx, bool open,
                             uint16_t duration_sec, int64_t now_epoch, uint32_t uptime_sec) {
    if (!ctx || zone_idx >= GROW02_MAX_ZONES) return false;
    ctx->telemetry.uptime_sec = uptime_sec;
    ctx->telemetry.epoch = now_epoch;

    if (!open) {
        ctx->zones[zone_idx].queued = false;
        ctx->zones[zone_idx].queued_trigger = TRIG_NONE;
        if (ctx->zones[zone_idx].valve_open) {
            close_zone_internal(ctx, zone_idx, HIST_STOPPED_MANUAL, now_epoch, uptime_sec);
        }
        return true;
    }

    /* Battery safety cutoff even for manual actuation */
    if (ctx->telemetry.vbat_mv > 0 && ctx->telemetry.vbat_mv < ctx->cfg.power.low_bat_cutoff_mv) {
        record_event(ctx, zone_idx, TRIG_MANUAL, HIST_ABORTED_LOWBAT, 0,
                     ctx->zones[zone_idx].moisture_pct, ctx->zones[zone_idx].moisture_pct, now_epoch);
        return false;
    }

    uint16_t dur = (duration_sec == 0) ? 120 : duration_sec;
    if (dur > ctx->cfg.zones[zone_idx].max_run_sec) {
        dur = ctx->cfg.zones[zone_idx].max_run_sec;
    }
    return enqueue_or_open_zone(ctx, zone_idx, TRIG_MANUAL, dur, now_epoch, uptime_sec);
}

void irrigation_tick(irrigation_ctx_t *ctx, int64_t now_epoch, uint32_t uptime_sec) {
    if (!ctx) return;
    ctx->telemetry.epoch = now_epoch;
    ctx->telemetry.uptime_sec = uptime_sec;
    ctx->telemetry.time_synced = (now_epoch >= GROW02_MIN_VALID_EPOCH);

    /* 1. Low battery hard guard */
    bool low_bat = (ctx->telemetry.vbat_mv > 0 &&
                    ctx->telemetry.vbat_mv < ctx->cfg.power.low_bat_cutoff_mv);
    if (low_bat) {
        if (irrigation_any_active_or_queued(ctx)) {
            irrigation_stop_all(ctx, HIST_ABORTED_LOWBAT, now_epoch);
        }
        return;
    }

    /* 2. Update currently running valves (countdown, timeout, moisture target stop, rain stop) */
    for (uint8_t i = 0; i < GROW02_MAX_ZONES; i++) {
        zone_runtime_t *rt = &ctx->zones[i];
        const zone_config_t *zc = &ctx->cfg.zones[i];
        if (!rt->valve_open) continue;

        uint32_t elapsed = (uptime_sec >= rt->open_since_uptime)
                               ? (uptime_sec - rt->open_since_uptime)
                               : 0;
        if (elapsed >= rt->target_duration_sec) {
            history_result_t res = (rt->target_duration_sec >= zc->max_run_sec &&
                                    rt->active_trigger == TRIG_MOISTURE)
                                       ? HIST_STOPPED_TIMEOUT
                                       : HIST_COMPLETED;
            close_zone_internal(ctx, i, res, now_epoch, uptime_sec);
            continue;
        }
        rt->remaining_sec = (uint16_t)(rt->target_duration_sec - elapsed);

        /* Automatic moisture-driven runs stop early when target moisture_high_pct is reached */
        if (rt->active_trigger != TRIG_MANUAL && !rt->sensor_fault &&
            (zc->strategy == ZONE_STRAT_MOISTURE_ONLY || zc->strategy == ZONE_STRAT_HYBRID) &&
            rt->moisture_pct >= zc->moisture_high_pct) {
            close_zone_internal(ctx, i, HIST_STOPPED_MOISTURE, now_epoch, uptime_sec);
            continue;
        }

        /* Auto runs stop if rain starts mid-watering */
        if (rt->active_trigger != TRIG_MANUAL && zc->rain_skip && ctx->telemetry.rain_detected) {
            close_zone_internal(ctx, i, HIST_SKIPPED_RAIN, now_epoch, uptime_sec);
            continue;
        }
    }

    /* 3. Promote queued zones whenever concurrency slot frees up */
    for (uint8_t i = 0; i < GROW02_MAX_ZONES; i++) {
        if (count_open_zones(ctx) >= ctx->cfg.power.max_concurrent_valves) break;
        zone_runtime_t *rt = &ctx->zones[i];
        if (rt->queued && !rt->valve_open) {
            open_zone_now(ctx, i, rt->queued_trigger, rt->queued_duration_sec, now_epoch, uptime_sec);
        }
    }

    /* 4. Evaluate automatic watering rules only in AUTO mode */
    if (ctx->cfg.mode != GARDEN_MODE_AUTO) return;

    struct tm lt;
    bool has_tm = get_local_tm(now_epoch, &lt);
    int64_t sched_key = has_tm ? make_sched_key(&lt) : 0;

    for (uint8_t i = 0; i < GROW02_MAX_ZONES; i++) {
        const zone_config_t *zc = &ctx->cfg.zones[i];
        zone_runtime_t *rt = &ctx->zones[i];

        if (!zc->enabled || rt->valve_open || rt->queued) continue;

        /* 4a. Check scheduled windows (SCHEDULE_ONLY and HYBRID) */
        if (has_tm && (zc->strategy == ZONE_STRAT_SCHEDULE_ONLY || zc->strategy == ZONE_STRAT_HYBRID)) {
            uint8_t today_bit = (uint8_t)(1u << lt.tm_wday);
            for (int s = 0; s < GROW02_SCHEDULES_PER_ZONE; s++) {
                const zone_schedule_t *sc = &zc->schedules[s];
                if (!sc->enabled) continue;
                if ((sc->days_mask & today_bit) == 0) continue;
                if (sc->hour != (uint8_t)lt.tm_hour || sc->minute != (uint8_t)lt.tm_min) continue;
                if (rt->last_sched_fired[s] == sched_key) continue;

                rt->last_sched_fired[s] = sched_key;

                if (zc->rain_skip && ctx->telemetry.rain_detected) {
                    record_event(ctx, i,
                                 (zc->strategy == ZONE_STRAT_HYBRID) ? TRIG_HYBRID : TRIG_SCHEDULE,
                                 HIST_SKIPPED_RAIN, 0, rt->moisture_pct, rt->moisture_pct, now_epoch);
                    continue;
                }

                if (zc->strategy == ZONE_STRAT_HYBRID && !rt->sensor_fault &&
                    rt->moisture_pct >= zc->moisture_low_pct) {
                    record_event(ctx, i, TRIG_HYBRID, HIST_SKIPPED_WET, 0,
                                 rt->moisture_pct, rt->moisture_pct, now_epoch);
                    continue;
                }

                enqueue_or_open_zone(ctx, i,
                                     (zc->strategy == ZONE_STRAT_HYBRID) ? TRIG_HYBRID : TRIG_SCHEDULE,
                                     sc->duration_sec, now_epoch, uptime_sec);
                break;
            }
        }

        if (rt->valve_open || rt->queued) continue;

        /* 4b. Check moisture threshold triggers (MOISTURE_ONLY or HYBRID emergency drought) */
        if (rt->sensor_fault) continue;
        if (zc->rain_skip && ctx->telemetry.rain_detected) continue;
        if (is_in_cooldown(ctx, i, now_epoch, uptime_sec)) continue;

        if (zc->strategy == ZONE_STRAT_MOISTURE_ONLY && rt->moisture_pct < zc->moisture_low_pct) {
            enqueue_or_open_zone(ctx, i, TRIG_MOISTURE, zc->max_run_sec, now_epoch, uptime_sec);
        } else if (zc->strategy == ZONE_STRAT_HYBRID && zc->emergency_low_pct > 0 &&
                   rt->moisture_pct < zc->emergency_low_pct) {
            uint16_t dur = zc->schedules[0].duration_sec;
            if (dur < 60) dur = 120;
            enqueue_or_open_zone(ctx, i, TRIG_EMERGENCY_DRY, dur, now_epoch, uptime_sec);
        }
    }
}

bool irrigation_any_active_or_queued(const irrigation_ctx_t *ctx) {
    if (!ctx) return false;
    for (int i = 0; i < GROW02_MAX_ZONES; i++) {
        if (ctx->zones[i].valve_open || ctx->zones[i].queued) return true;
    }
    return false;
}

uint32_t irrigation_seconds_until_next_schedule(const irrigation_ctx_t *ctx, int64_t now_epoch) {
    if (!ctx || ctx->cfg.mode != GARDEN_MODE_AUTO) return UINT32_MAX;
    struct tm lt;
    if (!get_local_tm(now_epoch, &lt)) return UINT32_MAX;

    uint32_t best = UINT32_MAX;
    int now_sec_of_day = lt.tm_hour * 3600 + lt.tm_min * 60 + lt.tm_sec;

    for (int i = 0; i < GROW02_MAX_ZONES; i++) {
        const zone_config_t *zc = &ctx->cfg.zones[i];
        if (!zc->enabled) continue;
        if (zc->strategy == ZONE_STRAT_MOISTURE_ONLY) continue;

        for (int s = 0; s < GROW02_SCHEDULES_PER_ZONE; s++) {
            const zone_schedule_t *sc = &zc->schedules[s];
            if (!sc->enabled || sc->days_mask == 0) continue;

            int target_sec_of_day = (int)sc->hour * 3600 + (int)sc->minute * 60;
            for (int day_off = 0; day_off <= 7; day_off++) {
                int wday = (lt.tm_wday + day_off) % 7;
                if ((sc->days_mask & (1u << wday)) == 0) continue;
                int delta = day_off * 86400 + (target_sec_of_day - now_sec_of_day);
                if (delta <= 15) continue; /* Already fired or passing now */
                if ((uint32_t)delta < best) best = (uint32_t)delta;
                break;
            }
        }
    }
    return best;
}
