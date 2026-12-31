#include "web_api.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "cJSON.h"
#include "nvs_store.h"

static cJSON *log_entry_to_json(const feed_log_entry_t *e)
{
    cJSON *obj = cJSON_CreateObject();
    if (!obj || !e) {
        return obj;
    }
    cJSON_AddNumberToObject(obj, "seq", (double)e->seq);
    cJSON_AddNumberToObject(obj, "timestamp", (double)e->timestamp);
    cJSON_AddStringToObject(obj, "source", feed_source_to_str(e->source));
    cJSON_AddNumberToObject(obj, "schedule_id", (double)e->schedule_id);
    cJSON_AddNumberToObject(obj, "portions", (double)e->portions);
    cJSON_AddNumberToObject(obj, "grams_est", (double)e->grams_est);
    cJSON_AddNumberToObject(obj, "open_ms", (double)e->open_ms);
    cJSON_AddBoolToObject(obj, "food_low", e->food_low);
    cJSON_AddStringToObject(obj, "result", feed_result_to_str(e->result));
    return obj;
}

char *web_api_build_status_json(const net_status_t *net,
                                const ir_status_t *ir,
                                const servo_status_t *servo,
                                const feed_stats_t *stats,
                                const next_schedule_info_t *next,
                                const feeder_settings_t *cfg)
{
    cJSON *root = cJSON_CreateObject();
    if (!root) {
        return NULL;
    }

    cJSON_AddStringToObject(root, "model", FEEDER_MODEL_NAME);
    cJSON_AddStringToObject(root, "fw_version", FEEDER_FW_VERSION);
    cJSON_AddBoolToObject(root, "auth_required", cfg && cfg->api_token[0] != '\0');

    if (net) {
        cJSON *n = cJSON_AddObjectToObject(root, "network");
        cJSON_AddStringToObject(n, "state", wifi_state_to_str(net->state));
        cJSON_AddStringToObject(n, "ssid", net->ssid);
        cJSON_AddStringToObject(n, "ap_ssid", net->ap_ssid);
        cJSON_AddStringToObject(n, "ip", net->ip);
        cJSON_AddNumberToObject(n, "rssi", (double)net->rssi);
        cJSON_AddBoolToObject(n, "ntp_synced", net->ntp_synced);
        cJSON_AddNumberToObject(n, "unix_time", (double)net->unix_time);
        cJSON_AddStringToObject(n, "iso_time", net->iso_time);
    }

    if (ir) {
        cJSON *i = cJSON_AddObjectToObject(root, "food");
        cJSON_AddBoolToObject(i, "low", ir->low_food);
        cJSON_AddBoolToObject(i, "raw_digital", ir->raw_digital);
        cJSON_AddNumberToObject(i, "adc_mv", (double)ir->adc_mv);
        cJSON_AddStringToObject(i, "ir_mode", ir->mode == IR_MODE_ANALOG ? "analog" : "digital");
    }

    if (servo) {
        cJSON *s = cJSON_AddObjectToObject(root, "servo");
        cJSON_AddBoolToObject(s, "busy", servo->busy);
        cJSON_AddNumberToObject(s, "current_deg", (double)servo->current_deg);
        cJSON_AddBoolToObject(s, "pwm_attached", servo->pwm_attached);
        cJSON_AddNumberToObject(s, "total_cycles", (double)servo->total_cycles);
        if (cfg) {
            cJSON_AddNumberToObject(s, "closed_deg", (double)cfg->closed_deg);
            cJSON_AddNumberToObject(s, "open_deg", (double)cfg->open_deg);
        }
    }

    if (stats) {
        cJSON *st = cJSON_AddObjectToObject(root, "stats");
        cJSON_AddNumberToObject(st, "today_feeds", (double)stats->today_feeds);
        cJSON_AddNumberToObject(st, "today_portions", (double)stats->today_portions);
        cJSON_AddNumberToObject(st, "today_grams", (double)stats->today_grams);
        cJSON_AddNumberToObject(st, "total_feeds", (double)stats->total_feeds);
        cJSON *d7 = cJSON_AddArrayToObject(st, "daily_grams_7d");
        for (int k = 0; k < 7; k++) {
            cJSON_AddItemToArray(d7, cJSON_CreateNumber((double)stats->daily_grams_7d[k]));
        }
    }

    if (next && next->has_next) {
        cJSON *nx = cJSON_AddObjectToObject(root, "next_schedule");
        cJSON_AddNumberToObject(nx, "id", (double)next->schedule_id);
        cJSON_AddNumberToObject(nx, "hour", (double)next->hour);
        cJSON_AddNumberToObject(nx, "minute", (double)next->minute);
        cJSON_AddNumberToObject(nx, "portions", (double)next->portions);
        cJSON_AddNumberToObject(nx, "minutes_until", (double)next->minutes_until);
        cJSON_AddStringToObject(nx, "label", next->label);
    } else {
        cJSON_AddNullToObject(root, "next_schedule");
    }

    char *out = cJSON_PrintUnformatted(root);
    cJSON_Delete(root);
    return out;
}

char *web_api_build_schedules_json(const feed_schedule_t *list, size_t count)
{
    cJSON *root = cJSON_CreateObject();
    if (!root) {
        return NULL;
    }
    cJSON *arr = cJSON_AddArrayToObject(root, "schedules");
    for (size_t i = 0; i < count; i++) {
        cJSON *item = cJSON_CreateObject();
        cJSON_AddNumberToObject(item, "id", (double)list[i].id);
        cJSON_AddBoolToObject(item, "enabled", list[i].enabled);
        cJSON_AddNumberToObject(item, "hour", (double)list[i].hour);
        cJSON_AddNumberToObject(item, "minute", (double)list[i].minute);
        cJSON_AddNumberToObject(item, "days_mask", (double)list[i].days_mask);
        cJSON_AddNumberToObject(item, "portions", (double)list[i].portions);
        cJSON_AddStringToObject(item, "label", list[i].label);
        cJSON_AddItemToArray(arr, item);
    }
    cJSON_AddNumberToObject(root, "max_schedules", FEEDER_MAX_SCHEDULES);
    char *out = cJSON_PrintUnformatted(root);
    cJSON_Delete(root);
    return out;
}

char *web_api_build_logs_json(const feed_log_entry_t *list, size_t count, const feed_stats_t *stats)
{
    cJSON *root = cJSON_CreateObject();
    if (!root) {
        return NULL;
    }
    cJSON *arr = cJSON_AddArrayToObject(root, "logs");
    for (size_t i = 0; i < count; i++) {
        cJSON_AddItemToArray(arr, log_entry_to_json(&list[i]));
    }
    if (stats) {
        cJSON *st = cJSON_AddObjectToObject(root, "stats");
        cJSON_AddNumberToObject(st, "today_feeds", (double)stats->today_feeds);
        cJSON_AddNumberToObject(st, "today_portions", (double)stats->today_portions);
        cJSON_AddNumberToObject(st, "today_grams", (double)stats->today_grams);
        cJSON_AddNumberToObject(st, "total_feeds", (double)stats->total_feeds);
        cJSON *d7 = cJSON_AddArrayToObject(st, "daily_grams_7d");
        for (int k = 0; k < 7; k++) {
            cJSON_AddItemToArray(d7, cJSON_CreateNumber((double)stats->daily_grams_7d[k]));
        }
    }
    char *out = cJSON_PrintUnformatted(root);
    cJSON_Delete(root);
    return out;
}

char *web_api_build_settings_json(const feeder_settings_t *cfg)
{
    if (!cfg) {
        return NULL;
    }
    cJSON *root = cJSON_CreateObject();
    if (!root) {
        return NULL;
    }
    cJSON_AddNumberToObject(root, "closed_deg", (double)cfg->closed_deg);
    cJSON_AddNumberToObject(root, "open_deg", (double)cfg->open_deg);
    cJSON_AddNumberToObject(root, "portion_ms", (double)cfg->portion_ms);
    cJSON_AddNumberToObject(root, "grams_per_portion", (double)cfg->grams_per_portion);
    cJSON_AddNumberToObject(root, "default_portions", (double)cfg->default_portions);
    cJSON_AddBoolToObject(root, "anti_jam_enabled", cfg->anti_jam_enabled);
    cJSON_AddBoolToObject(root, "buzzer_enabled", cfg->buzzer_enabled);
    cJSON_AddStringToObject(root, "ir_mode", cfg->ir_mode == IR_MODE_ANALOG ? "analog" : "digital");
    cJSON_AddBoolToObject(root, "ir_low_active_high", cfg->ir_low_active_high);
    cJSON_AddNumberToObject(root, "ir_adc_threshold_mv", (double)cfg->ir_adc_threshold_mv);
    cJSON_AddNumberToObject(root, "ir_adc_hysteresis_mv", (double)cfg->ir_adc_hysteresis_mv);
    cJSON_AddStringToObject(root, "timezone", cfg->timezone);
    /* Never expose raw API token back over GET */
    cJSON_AddBoolToObject(root, "api_token_set", cfg->api_token[0] != '\0');

    char *out = cJSON_PrintUnformatted(root);
    cJSON_Delete(root);
    return out;
}

char *web_api_build_feed_result_json(feed_result_t res, const feed_log_entry_t *entry)
{
    cJSON *root = cJSON_CreateObject();
    if (!root) {
        return NULL;
    }
    cJSON_AddBoolToObject(root, "ok", res == FEED_RES_OK || res == FEED_RES_LOW_FOOD_WARN);
    cJSON_AddStringToObject(root, "result", feed_result_to_str(res));
    if (entry) {
        cJSON_AddItemToObject(root, "entry", log_entry_to_json(entry));
    }
    char *out = cJSON_PrintUnformatted(root);
    cJSON_Delete(root);
    return out;
}

char *web_api_build_wifi_scan_json(const wifi_ap_info_t *aps, size_t count)
{
    cJSON *root = cJSON_CreateObject();
    if (!root) {
        return NULL;
    }
    cJSON *arr = cJSON_AddArrayToObject(root, "networks");
    for (size_t i = 0; i < count; i++) {
        cJSON *item = cJSON_CreateObject();
        cJSON_AddStringToObject(item, "ssid", aps[i].ssid);
        cJSON_AddNumberToObject(item, "rssi", (double)aps[i].rssi);
        cJSON_AddBoolToObject(item, "open", aps[i].open);
        cJSON_AddItemToArray(arr, item);
    }
    char *out = cJSON_PrintUnformatted(root);
    cJSON_Delete(root);
    return out;
}

bool web_api_parse_feed_req(const char *json, uint8_t *out_portions, feed_source_t *out_source)
{
    if (!out_portions || !out_source) {
        return false;
    }
    *out_portions = 1;
    *out_source = FEED_SRC_WEB;
    if (!json || json[0] == '\0') {
        return true;
    }
    cJSON *root = cJSON_Parse(json);
    if (!root) {
        return false;
    }
    cJSON *p = cJSON_GetObjectItemCaseSensitive(root, "portions");
    if (cJSON_IsNumber(p)) {
        int val = p->valueint;
        if (val < FEEDER_MIN_PORTIONS || val > FEEDER_MAX_PORTIONS) {
            cJSON_Delete(root);
            return false;
        }
        *out_portions = (uint8_t)val;
    }
    cJSON *src = cJSON_GetObjectItemCaseSensitive(root, "source");
    if (cJSON_IsString(src) && src->valuestring) {
        *out_source = feed_source_from_str(src->valuestring);
    }
    cJSON_Delete(root);
    return true;
}

bool web_api_parse_schedule_req(const char *json, feed_schedule_t *out_sched)
{
    if (!json || !out_sched) {
        return false;
    }
    cJSON *root = cJSON_Parse(json);
    if (!root) {
        return false;
    }

    feed_schedule_t s;
    memset(&s, 0, sizeof(s));
    s.enabled = true;
    s.days_mask = FEEDER_DAY_ALL;
    s.portions = 1;

    cJSON *id = cJSON_GetObjectItemCaseSensitive(root, "id");
    if (cJSON_IsNumber(id) && id->valueint >= 0 && id->valueint <= FEEDER_MAX_SCHEDULES) {
        s.id = (uint8_t)id->valueint;
    }
    cJSON *en = cJSON_GetObjectItemCaseSensitive(root, "enabled");
    if (cJSON_IsBool(en)) {
        s.enabled = cJSON_IsTrue(en);
    }

    cJSON *hr = cJSON_GetObjectItemCaseSensitive(root, "hour");
    cJSON *mn = cJSON_GetObjectItemCaseSensitive(root, "minute");
    if (!cJSON_IsNumber(hr) || !cJSON_IsNumber(mn) ||
        hr->valueint < 0 || hr->valueint > 23 ||
        mn->valueint < 0 || mn->valueint > 59) {
        cJSON_Delete(root);
        return false;
    }
    s.hour = (uint8_t)hr->valueint;
    s.minute = (uint8_t)mn->valueint;

    cJSON *dm = cJSON_GetObjectItemCaseSensitive(root, "days_mask");
    if (cJSON_IsNumber(dm)) {
        int mask = dm->valueint & (int)FEEDER_DAY_ALL;
        if (mask == 0) {
            cJSON_Delete(root);
            return false;
        }
        s.days_mask = (uint8_t)mask;
    }

    cJSON *pt = cJSON_GetObjectItemCaseSensitive(root, "portions");
    if (cJSON_IsNumber(pt)) {
        if (pt->valueint < FEEDER_MIN_PORTIONS || pt->valueint > FEEDER_MAX_PORTIONS) {
            cJSON_Delete(root);
            return false;
        }
        s.portions = (uint8_t)pt->valueint;
    }

    cJSON *lb = cJSON_GetObjectItemCaseSensitive(root, "label");
    if (cJSON_IsString(lb) && lb->valuestring) {
        strncpy(s.label, lb->valuestring, FEEDER_LABEL_LEN - 1);
    } else {
        snprintf(s.label, sizeof(s.label), "%02u:%02u 喂食", s.hour, s.minute);
    }

    cJSON_Delete(root);
    *out_sched = s;
    return true;
}

bool web_api_parse_settings_req(const char *json, const feeder_settings_t *current, feeder_settings_t *out_cfg)
{
    if (!json || !current || !out_cfg) {
        return false;
    }
    cJSON *root = cJSON_Parse(json);
    if (!root) {
        return false;
    }

    feeder_settings_t cfg = *current;
    cJSON *item;

    if ((item = cJSON_GetObjectItemCaseSensitive(root, "closed_deg")) && cJSON_IsNumber(item)) {
        cfg.closed_deg = (uint16_t)(item->valueint < 0 ? 0 : item->valueint);
    }
    if ((item = cJSON_GetObjectItemCaseSensitive(root, "open_deg")) && cJSON_IsNumber(item)) {
        cfg.open_deg = (uint16_t)(item->valueint < 0 ? 0 : item->valueint);
    }
    if ((item = cJSON_GetObjectItemCaseSensitive(root, "portion_ms")) && cJSON_IsNumber(item)) {
        cfg.portion_ms = (uint16_t)(item->valueint < 0 ? 0 : item->valueint);
    }
    if ((item = cJSON_GetObjectItemCaseSensitive(root, "grams_per_portion")) && cJSON_IsNumber(item)) {
        cfg.grams_per_portion = (uint16_t)(item->valueint < 0 ? 0 : item->valueint);
    }
    if ((item = cJSON_GetObjectItemCaseSensitive(root, "default_portions")) && cJSON_IsNumber(item)) {
        cfg.default_portions = (uint8_t)(item->valueint < 1 ? 1 : item->valueint);
    }
    if ((item = cJSON_GetObjectItemCaseSensitive(root, "anti_jam_enabled")) && cJSON_IsBool(item)) {
        cfg.anti_jam_enabled = cJSON_IsTrue(item);
    }
    if ((item = cJSON_GetObjectItemCaseSensitive(root, "buzzer_enabled")) && cJSON_IsBool(item)) {
        cfg.buzzer_enabled = cJSON_IsTrue(item);
    }
    if ((item = cJSON_GetObjectItemCaseSensitive(root, "ir_mode")) && cJSON_IsString(item) && item->valuestring) {
        cfg.ir_mode = (strcmp(item->valuestring, "analog") == 0) ? IR_MODE_ANALOG : IR_MODE_DIGITAL;
    }
    if ((item = cJSON_GetObjectItemCaseSensitive(root, "ir_low_active_high")) && cJSON_IsBool(item)) {
        cfg.ir_low_active_high = cJSON_IsTrue(item);
    }
    if ((item = cJSON_GetObjectItemCaseSensitive(root, "ir_adc_threshold_mv")) && cJSON_IsNumber(item)) {
        cfg.ir_adc_threshold_mv = (uint16_t)(item->valueint < 0 ? 0 : item->valueint);
    }
    if ((item = cJSON_GetObjectItemCaseSensitive(root, "ir_adc_hysteresis_mv")) && cJSON_IsNumber(item)) {
        cfg.ir_adc_hysteresis_mv = (uint16_t)(item->valueint < 0 ? 0 : item->valueint);
    }
    if ((item = cJSON_GetObjectItemCaseSensitive(root, "timezone")) && cJSON_IsString(item) && item->valuestring) {
        strncpy(cfg.timezone, item->valuestring, sizeof(cfg.timezone) - 1);
        cfg.timezone[sizeof(cfg.timezone) - 1] = '\0';
    }
    if ((item = cJSON_GetObjectItemCaseSensitive(root, "api_token")) && cJSON_IsString(item) && item->valuestring) {
        strncpy(cfg.api_token, item->valuestring, sizeof(cfg.api_token) - 1);
        cfg.api_token[sizeof(cfg.api_token) - 1] = '\0';
    }

    cJSON_Delete(root);
    nvs_store_sanitize_settings(&cfg);
    *out_cfg = cfg;
    return true;
}

bool web_api_parse_servo_test_req(const char *json, const feeder_settings_t *cfg, uint16_t *out_angle)
{
    if (!json || !cfg || !out_angle) {
        return false;
    }
    cJSON *root = cJSON_Parse(json);
    if (!root) {
        return false;
    }

    bool ok = false;
    cJSON *act = cJSON_GetObjectItemCaseSensitive(root, "action");
    cJSON *ang = cJSON_GetObjectItemCaseSensitive(root, "angle");

    if (cJSON_IsString(act) && act->valuestring) {
        if (strcmp(act->valuestring, "close") == 0) {
            *out_angle = cfg->closed_deg;
            ok = true;
        } else if (strcmp(act->valuestring, "open") == 0) {
            *out_angle = cfg->open_deg;
            ok = true;
        } else if (strcmp(act->valuestring, "half") == 0) {
            *out_angle = (uint16_t)((cfg->closed_deg + cfg->open_deg) / 2U);
            ok = true;
        }
    } else if (cJSON_IsNumber(ang)) {
        if (ang->valueint >= FEEDER_SERVO_MIN_DEG && ang->valueint <= FEEDER_SERVO_MAX_DEG) {
            *out_angle = (uint16_t)ang->valueint;
            ok = true;
        }
    }

    cJSON_Delete(root);
    return ok;
}

bool web_api_parse_wifi_connect_req(const char *json, char *ssid_out, size_t ssid_cap,
                                    char *pass_out, size_t pass_cap)
{
    if (!json || !ssid_out || ssid_cap < 2 || !pass_out || pass_cap < 2) {
        return false;
    }
    cJSON *root = cJSON_Parse(json);
    if (!root) {
        return false;
    }
    cJSON *s = cJSON_GetObjectItemCaseSensitive(root, "ssid");
    if (!cJSON_IsString(s) || !s->valuestring || s->valuestring[0] == '\0') {
        cJSON_Delete(root);
        return false;
    }
    strncpy(ssid_out, s->valuestring, ssid_cap - 1);
    ssid_out[ssid_cap - 1] = '\0';

    pass_out[0] = '\0';
    cJSON *p = cJSON_GetObjectItemCaseSensitive(root, "password");
    if (cJSON_IsString(p) && p->valuestring) {
        strncpy(pass_out, p->valuestring, pass_cap - 1);
        pass_out[pass_cap - 1] = '\0';
    }

    cJSON_Delete(root);
    return true;
}

bool web_api_check_token(const char *configured_token, const char *provided_token)
{
    if (!configured_token || configured_token[0] == '\0') {
        return true;
    }
    if (!provided_token) {
        return false;
    }
    size_t len_a = strlen(configured_token);
    size_t len_b = strlen(provided_token);
    if (len_a != len_b) {
        return false;
    }
    unsigned char diff = 0;
    for (size_t i = 0; i < len_a; i++) {
        diff |= (unsigned char)(configured_token[i] ^ provided_token[i]);
    }
    return diff == 0;
}
