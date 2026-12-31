#include "api_router.h"
#include "cJSON.h"
#include "config_store.h"
#include "history_log.h"
#include "ntp_sync.h"
#include "power_mgr.h"
#include "valve_ctrl.h"
#include "wifi_mgr.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static api_response_t make_json_resp(int code, cJSON *obj) {
    api_response_t r = { .status_code = code, .json_body = NULL };
    if (obj) {
        r.json_body = cJSON_PrintUnformatted(obj);
        cJSON_Delete(obj);
    }
    if (!r.json_body) {
        r.json_body = strdup("{\"ok\":false,\"error\":\"oom\"}");
        r.status_code = 500;
    }
    return r;
}

static api_response_t make_error(int code, const char *msg) {
    cJSON *root = cJSON_CreateObject();
    cJSON_AddBoolToObject(root, "ok", false);
    cJSON_AddStringToObject(root, "error", msg ? msg : "error");
    return make_json_resp(code, root);
}

static cJSON *serialize_zone_cfg(const zone_config_t *zc) {
    cJSON *z = cJSON_CreateObject();
    cJSON_AddNumberToObject(z, "id", zc->id);
    cJSON_AddBoolToObject(z, "enabled", zc->enabled);
    cJSON_AddStringToObject(z, "name", zc->name);
    cJSON_AddStringToObject(z, "strategy", zone_strategy_to_str(zc->strategy));
    cJSON_AddNumberToObject(z, "moisture_low_pct", zc->moisture_low_pct);
    cJSON_AddNumberToObject(z, "moisture_high_pct", zc->moisture_high_pct);
    cJSON_AddNumberToObject(z, "emergency_low_pct", zc->emergency_low_pct);
    cJSON_AddNumberToObject(z, "max_run_sec", zc->max_run_sec);
    cJSON_AddNumberToObject(z, "cooldown_sec", zc->cooldown_sec);
    cJSON_AddBoolToObject(z, "rain_skip", zc->rain_skip);
    cJSON_AddNumberToObject(z, "dry_mv", zc->dry_mv);
    cJSON_AddNumberToObject(z, "wet_mv", zc->wet_mv);

    cJSON *scheds = cJSON_CreateArray();
    for (int s = 0; s < GROW02_SCHEDULES_PER_ZONE; s++) {
        cJSON *sc = cJSON_CreateObject();
        cJSON_AddBoolToObject(sc, "enabled", zc->schedules[s].enabled);
        cJSON_AddNumberToObject(sc, "days_mask", zc->schedules[s].days_mask);
        cJSON_AddNumberToObject(sc, "hour", zc->schedules[s].hour);
        cJSON_AddNumberToObject(sc, "minute", zc->schedules[s].minute);
        cJSON_AddNumberToObject(sc, "duration_sec", zc->schedules[s].duration_sec);
        cJSON_AddItemToArray(scheds, sc);
    }
    cJSON_AddItemToObject(z, "schedules", scheds);
    return z;
}

static cJSON *serialize_power(const power_config_t *p) {
    cJSON *obj = cJSON_CreateObject();
    cJSON_AddBoolToObject(obj, "deep_sleep_enabled", p->deep_sleep_enabled);
    cJSON_AddNumberToObject(obj, "wake_interval_sec", p->wake_interval_sec);
    cJSON_AddNumberToObject(obj, "web_window_sec", p->web_window_sec);
    cJSON_AddNumberToObject(obj, "low_bat_cutoff_mv", p->low_bat_cutoff_mv);
    cJSON_AddNumberToObject(obj, "wifi_sync_interval_sec", p->wifi_sync_interval_sec);
    cJSON_AddBoolToObject(obj, "valve_active_high", p->valve_active_high);
    cJSON_AddNumberToObject(obj, "max_concurrent_valves", p->max_concurrent_valves);
    return obj;
}

static api_response_t handle_get_status(irrigation_ctx_t *ctx) {
    cJSON *root = cJSON_CreateObject();
    cJSON_AddBoolToObject(root, "ok", true);
    cJSON_AddStringToObject(root, "fw_version", GROW02_FW_VERSION);
    cJSON_AddStringToObject(root, "mode", garden_mode_to_str(ctx->cfg.mode));
    cJSON_AddStringToObject(root, "tz", ctx->cfg.tz);
    cJSON_AddNumberToObject(root, "epoch", (double)ctx->telemetry.epoch);
    cJSON_AddNumberToObject(root, "uptime_sec", (double)ctx->telemetry.uptime_sec);
    cJSON_AddBoolToObject(root, "time_synced", ctx->telemetry.time_synced);
    cJSON_AddNumberToObject(root, "vbat_mv", ctx->telemetry.vbat_mv);
    cJSON_AddNumberToObject(root, "vbat_pct", ctx->telemetry.vbat_pct);
    cJSON_AddBoolToObject(root, "rain_detected", ctx->telemetry.rain_detected);
    cJSON_AddBoolToObject(root, "wifi_connected", ctx->telemetry.wifi_connected);
    cJSON_AddBoolToObject(root, "ap_mode", ctx->telemetry.ap_mode);
    cJSON_AddNumberToObject(root, "wifi_rssi", ctx->telemetry.wifi_rssi);
    cJSON_AddStringToObject(root, "ip", ctx->telemetry.ip_str);
    cJSON_AddStringToObject(root, "wake_reason", ctx->telemetry.wake_reason);

    uint32_t next_sleep = power_mgr_compute_sleep_sec(ctx, ctx->telemetry.epoch);
    cJSON_AddNumberToObject(root, "next_sleep_sec", (double)next_sleep);
    cJSON_AddItemToObject(root, "power", serialize_power(&ctx->cfg.power));

    cJSON *zones = cJSON_CreateArray();
    for (int i = 0; i < GROW02_MAX_ZONES; i++) {
        const zone_config_t *zc = &ctx->cfg.zones[i];
        const zone_runtime_t *rt = &ctx->zones[i];
        cJSON *z = serialize_zone_cfg(zc);
        cJSON_AddNumberToObject(z, "moisture_pct", rt->moisture_pct);
        cJSON_AddNumberToObject(z, "raw_mv", rt->raw_mv);
        cJSON_AddBoolToObject(z, "sensor_fault", rt->sensor_fault);
        cJSON_AddBoolToObject(z, "valve_open", rt->valve_open);
        cJSON_AddBoolToObject(z, "queued", rt->queued);
        cJSON_AddStringToObject(z, "active_trigger", trigger_source_to_str(rt->active_trigger));
        cJSON_AddNumberToObject(z, "remaining_sec", rt->remaining_sec);
        cJSON_AddNumberToObject(z, "target_duration_sec", rt->target_duration_sec);
        cJSON_AddNumberToObject(z, "last_watered_epoch", (double)rt->last_watered_epoch);
        cJSON_AddItemToArray(zones, z);
    }
    cJSON_AddItemToObject(root, "zones", zones);
    return make_json_resp(200, root);
}

static api_response_t handle_post_mode(irrigation_ctx_t *ctx, const char *body) {
    cJSON *in = cJSON_Parse(body ? body : "");
    if (!in) return make_error(400, "invalid_json");

    cJSON *mode_item = cJSON_GetObjectItemCaseSensitive(in, "mode");
    if (cJSON_IsString(mode_item) && mode_item->valuestring) {
        if (strcmp(mode_item->valuestring, "auto") == 0) {
            irrigation_set_mode(ctx, GARDEN_MODE_AUTO, ctx->telemetry.epoch);
        } else if (strcmp(mode_item->valuestring, "manual") == 0) {
            irrigation_set_mode(ctx, GARDEN_MODE_MANUAL, ctx->telemetry.epoch);
        } else {
            cJSON_Delete(in);
            return make_error(400, "mode must be 'auto' or 'manual'");
        }
    }

    cJSON *stay = cJSON_GetObjectItemCaseSensitive(in, "stay_awake_sec");
    if (cJSON_IsNumber(stay) && stay->valueint > 0) {
        power_mgr_extend_stay_awake(ctx, (uint32_t)stay->valueint, ctx->telemetry.uptime_sec);
    }

    cJSON_Delete(in);
    cJSON *out = cJSON_CreateObject();
    cJSON_AddBoolToObject(out, "ok", true);
    cJSON_AddStringToObject(out, "mode", garden_mode_to_str(ctx->cfg.mode));
    return make_json_resp(200, out);
}

static api_response_t handle_post_valve(irrigation_ctx_t *ctx, int zone_id, const char *body) {
    if (zone_id < 1 || zone_id > GROW02_MAX_ZONES) {
        return make_error(404, "zone_not_found");
    }
    cJSON *in = cJSON_Parse(body ? body : "");
    if (!in) return make_error(400, "invalid_json");

    cJSON *open_item = cJSON_GetObjectItemCaseSensitive(in, "open");
    if (!cJSON_IsBool(open_item)) {
        cJSON_Delete(in);
        return make_error(400, "missing boolean 'open'");
    }
    bool open = cJSON_IsTrue(open_item);
    uint16_t dur = 120;
    cJSON *dur_item = cJSON_GetObjectItemCaseSensitive(in, "duration_sec");
    if (cJSON_IsNumber(dur_item) && dur_item->valueint > 0) {
        int v = dur_item->valueint;
        dur = (v > 3600) ? 3600 : (uint16_t)v;
    }
    cJSON_Delete(in);

    bool ok = irrigation_manual_valve(ctx, (uint8_t)(zone_id - 1), open, dur,
                                      ctx->telemetry.epoch, ctx->telemetry.uptime_sec);
    if (!ok) {
        return make_error(409, "valve_blocked_or_low_battery");
    }

    cJSON *out = cJSON_CreateObject();
    cJSON_AddBoolToObject(out, "ok", true);
    cJSON_AddNumberToObject(out, "zone_id", zone_id);
    cJSON_AddBoolToObject(out, "valve_open", ctx->zones[zone_id - 1].valve_open);
    cJSON_AddBoolToObject(out, "queued", ctx->zones[zone_id - 1].queued);
    cJSON_AddNumberToObject(out, "remaining_sec", ctx->zones[zone_id - 1].remaining_sec);
    return make_json_resp(200, out);
}

static api_response_t handle_put_zone(irrigation_ctx_t *ctx, int zone_id, const char *body) {
    if (zone_id < 1 || zone_id > GROW02_MAX_ZONES) {
        return make_error(404, "zone_not_found");
    }
    cJSON *in = cJSON_Parse(body ? body : "");
    if (!in) return make_error(400, "invalid_json");

    zone_config_t *zc = &ctx->cfg.zones[zone_id - 1];
    cJSON *item = NULL;

    if (cJSON_IsBool((item = cJSON_GetObjectItemCaseSensitive(in, "enabled")))) {
        zc->enabled = cJSON_IsTrue(item);
    }
    if (cJSON_IsString((item = cJSON_GetObjectItemCaseSensitive(in, "name"))) && item->valuestring) {
        snprintf(zc->name, sizeof(zc->name), "%s", item->valuestring);
    }
    if (cJSON_IsString((item = cJSON_GetObjectItemCaseSensitive(in, "strategy"))) && item->valuestring) {
        if (strcmp(item->valuestring, "moisture") == 0) zc->strategy = ZONE_STRAT_MOISTURE_ONLY;
        else if (strcmp(item->valuestring, "schedule") == 0) zc->strategy = ZONE_STRAT_SCHEDULE_ONLY;
        else if (strcmp(item->valuestring, "hybrid") == 0) zc->strategy = ZONE_STRAT_HYBRID;
    }
    if (cJSON_IsNumber((item = cJSON_GetObjectItemCaseSensitive(in, "moisture_low_pct")))) {
        zc->moisture_low_pct = (uint8_t)item->valueint;
    }
    if (cJSON_IsNumber((item = cJSON_GetObjectItemCaseSensitive(in, "moisture_high_pct")))) {
        zc->moisture_high_pct = (uint8_t)item->valueint;
    }
    if (cJSON_IsNumber((item = cJSON_GetObjectItemCaseSensitive(in, "emergency_low_pct")))) {
        zc->emergency_low_pct = (uint8_t)item->valueint;
    }
    if (cJSON_IsNumber((item = cJSON_GetObjectItemCaseSensitive(in, "max_run_sec")))) {
        zc->max_run_sec = (uint16_t)item->valueint;
    }
    if (cJSON_IsNumber((item = cJSON_GetObjectItemCaseSensitive(in, "cooldown_sec")))) {
        zc->cooldown_sec = (uint32_t)item->valueint;
    }
    if (cJSON_IsBool((item = cJSON_GetObjectItemCaseSensitive(in, "rain_skip")))) {
        zc->rain_skip = cJSON_IsTrue(item);
    }
    if (cJSON_IsNumber((item = cJSON_GetObjectItemCaseSensitive(in, "dry_mv")))) {
        zc->dry_mv = (uint16_t)item->valueint;
    }
    if (cJSON_IsNumber((item = cJSON_GetObjectItemCaseSensitive(in, "wet_mv")))) {
        zc->wet_mv = (uint16_t)item->valueint;
    }

    cJSON *scheds = cJSON_GetObjectItemCaseSensitive(in, "schedules");
    if (cJSON_IsArray(scheds)) {
        int n = cJSON_GetArraySize(scheds);
        if (n > GROW02_SCHEDULES_PER_ZONE) n = GROW02_SCHEDULES_PER_ZONE;
        for (int s = 0; s < n; s++) {
            cJSON *sc = cJSON_GetArrayItem(scheds, s);
            if (!sc) continue;
            cJSON *f = NULL;
            if (cJSON_IsBool((f = cJSON_GetObjectItemCaseSensitive(sc, "enabled")))) {
                zc->schedules[s].enabled = cJSON_IsTrue(f);
            }
            if (cJSON_IsNumber((f = cJSON_GetObjectItemCaseSensitive(sc, "days_mask")))) {
                zc->schedules[s].days_mask = (uint8_t)f->valueint;
            }
            if (cJSON_IsNumber((f = cJSON_GetObjectItemCaseSensitive(sc, "hour")))) {
                zc->schedules[s].hour = (uint8_t)f->valueint;
            }
            if (cJSON_IsNumber((f = cJSON_GetObjectItemCaseSensitive(sc, "minute")))) {
                zc->schedules[s].minute = (uint8_t)f->valueint;
            }
            if (cJSON_IsNumber((f = cJSON_GetObjectItemCaseSensitive(sc, "duration_sec")))) {
                zc->schedules[s].duration_sec = (uint16_t)f->valueint;
            }
        }
    }

    cJSON_Delete(in);
    config_store_validate_and_clamp(&ctx->cfg);
    config_store_save(&ctx->cfg);

    cJSON *out = cJSON_CreateObject();
    cJSON_AddBoolToObject(out, "ok", true);
    cJSON_AddItemToObject(out, "zone", serialize_zone_cfg(zc));
    return make_json_resp(200, out);
}

static api_response_t handle_get_history(irrigation_ctx_t *ctx) {
    history_entry_t list[GROW02_MAX_HISTORY];
    size_t n = history_log_get_recent(&ctx->history, list, GROW02_MAX_HISTORY);

    cJSON *root = cJSON_CreateObject();
    cJSON_AddBoolToObject(root, "ok", true);
    cJSON_AddNumberToObject(root, "count", (double)n);
    cJSON *arr = cJSON_CreateArray();
    for (size_t i = 0; i < n; i++) {
        cJSON *e = cJSON_CreateObject();
        cJSON_AddNumberToObject(e, "timestamp", (double)list[i].timestamp);
        cJSON_AddNumberToObject(e, "zone_id", list[i].zone_id);
        cJSON_AddStringToObject(e, "trigger", trigger_source_to_str((trigger_source_t)list[i].trigger));
        cJSON_AddStringToObject(e, "result", history_result_to_str((history_result_t)list[i].result));
        cJSON_AddNumberToObject(e, "duration_sec", list[i].duration_sec);
        cJSON_AddNumberToObject(e, "moisture_before", list[i].moisture_before);
        cJSON_AddNumberToObject(e, "moisture_after", list[i].moisture_after);
        cJSON_AddNumberToObject(e, "vbat_mv", list[i].vbat_mv);
        cJSON_AddItemToArray(arr, e);
    }
    cJSON_AddItemToObject(root, "history", arr);
    return make_json_resp(200, root);
}

static api_response_t handle_put_power(irrigation_ctx_t *ctx, const char *body) {
    cJSON *in = cJSON_Parse(body ? body : "");
    if (!in) return make_error(400, "invalid_json");

    power_config_t *p = &ctx->cfg.power;
    cJSON *item = NULL;
    if (cJSON_IsBool((item = cJSON_GetObjectItemCaseSensitive(in, "deep_sleep_enabled")))) {
        p->deep_sleep_enabled = cJSON_IsTrue(item);
    }
    if (cJSON_IsNumber((item = cJSON_GetObjectItemCaseSensitive(in, "wake_interval_sec")))) {
        p->wake_interval_sec = (uint32_t)item->valueint;
    }
    if (cJSON_IsNumber((item = cJSON_GetObjectItemCaseSensitive(in, "web_window_sec")))) {
        p->web_window_sec = (uint32_t)item->valueint;
    }
    if (cJSON_IsNumber((item = cJSON_GetObjectItemCaseSensitive(in, "low_bat_cutoff_mv")))) {
        p->low_bat_cutoff_mv = (uint16_t)item->valueint;
    }
    if (cJSON_IsNumber((item = cJSON_GetObjectItemCaseSensitive(in, "wifi_sync_interval_sec")))) {
        p->wifi_sync_interval_sec = (uint32_t)item->valueint;
    }
    if (cJSON_IsBool((item = cJSON_GetObjectItemCaseSensitive(in, "valve_active_high")))) {
        p->valve_active_high = cJSON_IsTrue(item);
    }
    if (cJSON_IsNumber((item = cJSON_GetObjectItemCaseSensitive(in, "max_concurrent_valves")))) {
        p->max_concurrent_valves = (uint8_t)item->valueint;
    }

    cJSON_Delete(in);
    config_store_validate_and_clamp(&ctx->cfg);
    valve_ctrl_set_polarity(ctx->cfg.power.valve_active_high);
    config_store_save(&ctx->cfg);

    cJSON *out = cJSON_CreateObject();
    cJSON_AddBoolToObject(out, "ok", true);
    cJSON_AddItemToObject(out, "power", serialize_power(&ctx->cfg.power));
    return make_json_resp(200, out);
}

static api_response_t handle_get_wifi(irrigation_ctx_t *ctx) {
    cJSON *root = cJSON_CreateObject();
    cJSON_AddBoolToObject(root, "ok", true);
    cJSON_AddStringToObject(root, "ssid", ctx->cfg.wifi_ssid);
    cJSON_AddBoolToObject(root, "has_password", ctx->cfg.wifi_pass[0] != '\0');
    cJSON_AddStringToObject(root, "tz", ctx->cfg.tz);
    cJSON_AddStringToObject(root, "ntp_primary", ctx->cfg.ntp_primary);
    cJSON_AddStringToObject(root, "ntp_secondary", ctx->cfg.ntp_secondary);
    cJSON_AddBoolToObject(root, "connected", ctx->telemetry.wifi_connected);
    cJSON_AddBoolToObject(root, "ap_mode", ctx->telemetry.ap_mode);
    cJSON_AddNumberToObject(root, "rssi", ctx->telemetry.wifi_rssi);
    cJSON_AddStringToObject(root, "ip", ctx->telemetry.ip_str);

    wifi_ap_item_t aps[12];
    size_t n = wifi_mgr_scan(aps, 12);
    cJSON *arr = cJSON_CreateArray();
    for (size_t i = 0; i < n; i++) {
        cJSON *ap = cJSON_CreateObject();
        cJSON_AddStringToObject(ap, "ssid", aps[i].ssid);
        cJSON_AddNumberToObject(ap, "rssi", aps[i].rssi);
        cJSON_AddNumberToObject(ap, "authmode", aps[i].authmode);
        cJSON_AddItemToArray(arr, ap);
    }
    cJSON_AddItemToObject(root, "scan", arr);
    return make_json_resp(200, root);
}

static api_response_t handle_post_wifi(irrigation_ctx_t *ctx, const char *body,
                                       const api_callbacks_t *cbs) {
    cJSON *in = cJSON_Parse(body ? body : "");
    if (!in) return make_error(400, "invalid_json");

    cJSON *item = NULL;
    bool wifi_changed = false;
    if (cJSON_IsString((item = cJSON_GetObjectItemCaseSensitive(in, "ssid"))) && item->valuestring) {
        snprintf(ctx->cfg.wifi_ssid, sizeof(ctx->cfg.wifi_ssid), "%s", item->valuestring);
        wifi_changed = true;
    }
    if (cJSON_IsString((item = cJSON_GetObjectItemCaseSensitive(in, "password"))) && item->valuestring) {
        snprintf(ctx->cfg.wifi_pass, sizeof(ctx->cfg.wifi_pass), "%s", item->valuestring);
        wifi_changed = true;
    }
    if (cJSON_IsString((item = cJSON_GetObjectItemCaseSensitive(in, "tz"))) && item->valuestring) {
        snprintf(ctx->cfg.tz, sizeof(ctx->cfg.tz), "%s", item->valuestring);
        ntp_sync_apply_timezone(ctx->cfg.tz);
    }
    if (cJSON_IsString((item = cJSON_GetObjectItemCaseSensitive(in, "ntp_primary"))) && item->valuestring) {
        snprintf(ctx->cfg.ntp_primary, sizeof(ctx->cfg.ntp_primary), "%s", item->valuestring);
    }
    if (cJSON_IsString((item = cJSON_GetObjectItemCaseSensitive(in, "ntp_secondary"))) && item->valuestring) {
        snprintf(ctx->cfg.ntp_secondary, sizeof(ctx->cfg.ntp_secondary), "%s", item->valuestring);
    }

    cJSON_Delete(in);
    config_store_validate_and_clamp(&ctx->cfg);
    config_store_save(&ctx->cfg);

    if (wifi_changed && cbs && cbs->on_wifi_reconfig) {
        cbs->on_wifi_reconfig(ctx);
    }

    cJSON *out = cJSON_CreateObject();
    cJSON_AddBoolToObject(out, "ok", true);
    cJSON_AddBoolToObject(out, "reconnecting", wifi_changed);
    return make_json_resp(200, out);
}

api_response_t api_router_dispatch(irrigation_ctx_t *ctx,
                                   const char *method,
                                   const char *path,
                                   const char *req_body,
                                   const api_callbacks_t *cbs) {
    if (!ctx || !method || !path) return make_error(400, "bad_request");

    if (cbs && cbs->on_http_activity) {
        cbs->on_http_activity(ctx);
    }

    if (strcmp(method, "GET") == 0 && strcmp(path, "/api/status") == 0) {
        return handle_get_status(ctx);
    }
    if (strcmp(method, "POST") == 0 && strcmp(path, "/api/mode") == 0) {
        return handle_post_mode(ctx, req_body);
    }
    if (strcmp(method, "POST") == 0 && strcmp(path, "/api/zones/stop-all") == 0) {
        irrigation_stop_all(ctx, HIST_STOPPED_MANUAL, ctx->telemetry.epoch);
        cJSON *out = cJSON_CreateObject();
        cJSON_AddBoolToObject(out, "ok", true);
        return make_json_resp(200, out);
    }
    if (strcmp(method, "GET") == 0 && strcmp(path, "/api/zones") == 0) {
        cJSON *root = cJSON_CreateObject();
        cJSON_AddBoolToObject(root, "ok", true);
        cJSON *arr = cJSON_CreateArray();
        for (int i = 0; i < GROW02_MAX_ZONES; i++) {
            cJSON_AddItemToArray(arr, serialize_zone_cfg(&ctx->cfg.zones[i]));
        }
        cJSON_AddItemToObject(root, "zones", arr);
        return make_json_resp(200, root);
    }

    /* /api/zones/{id}/valve or /api/zones/{id} */
    if (strncmp(path, "/api/zones/", 11) == 0) {
        int zone_id = atoi(path + 11);
        const char *slash = strchr(path + 11, '/');
        if (slash && strcmp(slash, "/valve") == 0 && strcmp(method, "POST") == 0) {
            return handle_post_valve(ctx, zone_id, req_body);
        }
        if (!slash && strcmp(method, "PUT") == 0) {
            return handle_put_zone(ctx, zone_id, req_body);
        }
    }

    if (strcmp(path, "/api/history") == 0) {
        if (strcmp(method, "GET") == 0) {
            return handle_get_history(ctx);
        }
        if (strcmp(method, "DELETE") == 0) {
            history_log_clear(&ctx->history);
            cJSON *out = cJSON_CreateObject();
            cJSON_AddBoolToObject(out, "ok", true);
            return make_json_resp(200, out);
        }
    }

    if (strcmp(path, "/api/power") == 0) {
        if (strcmp(method, "GET") == 0) {
            cJSON *out = cJSON_CreateObject();
            cJSON_AddBoolToObject(out, "ok", true);
            cJSON_AddItemToObject(out, "power", serialize_power(&ctx->cfg.power));
            return make_json_resp(200, out);
        }
        if (strcmp(method, "PUT") == 0) {
            return handle_put_power(ctx, req_body);
        }
    }

    if (strcmp(path, "/api/wifi") == 0) {
        if (strcmp(method, "GET") == 0) return handle_get_wifi(ctx);
        if (strcmp(method, "POST") == 0) return handle_post_wifi(ctx, req_body, cbs);
    }

    if (strcmp(method, "POST") == 0 && strcmp(path, "/api/sensors/sample") == 0) {
        if (cbs && cbs->on_sample_now) {
            cbs->on_sample_now(ctx);
        }
        return handle_get_status(ctx);
    }

    return make_error(404, "not_found");
}
