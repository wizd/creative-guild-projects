#include "aquarium_ctrl.h"

#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void aqua_config_set_defaults(aqua_config_t *cfg)
{
    if (cfg == NULL) {
        return;
    }
    memset(cfg, 0, sizeof(*cfg));

    cfg->temp_target_c       = 25.0f;
    cfg->temp_hysteresis_c   = 0.5f;
    cfg->temp_alarm_hi_c     = 29.0f;
    cfg->temp_alarm_lo_c     = 21.0f;
    cfg->temp_critical_max_c = 32.0f;
    cfg->heater_min_on_s     = 30U;
    cfg->heater_min_off_s    = 30U;
    cfg->heater_override     = AQUA_OVERRIDE_AUTO;

    cfg->ph_alarm_lo = 6.2f;
    cfg->ph_alarm_hi = 8.2f;
    cfg->ph_cal      = ph_sensor_default_cal();

    cfg->pump_enabled         = true;
    cfg->pump_override        = AQUA_OVERRIDE_AUTO;
    cfg->pump_min_ma          = 80.0f;
    cfg->pump_max_ma          = 2500.0f;
    cfg->pump_off_leak_ma     = 150.0f;
    cfg->pump_startup_grace_s = 3U;
    cfg->pump_pause_on_feed   = true;
    cfg->pump_feed_pause_s    = 300U;

    cfg->light_schedule_enabled = true;
    cfg->light_on_min           = 8U * 60U;   /* 08:00 */
    cfg->light_off_min          = 20U * 60U;  /* 20:00 */
    cfg->light_ramp_min         = 30U;
    cfg->light_max_pct          = 85U;
    cfg->light_override         = AQUA_OVERRIDE_AUTO;
    cfg->light_manual_pct       = 80U;

    /* Default 2 daily feed slots: 08:30 (1 portion) and 18:30 (1 portion) */
    cfg->feed_slots[0].enabled  = true;
    cfg->feed_slots[0].hour     = 8U;
    cfg->feed_slots[0].minute   = 30U;
    cfg->feed_slots[0].portions = 1U;

    cfg->feed_slots[1].enabled  = true;
    cfg->feed_slots[1].hour     = 18U;
    cfg->feed_slots[1].minute   = 30U;
    cfg->feed_slots[1].portions = 1U;

    cfg->servo_rest_us = 600U;
    cfg->servo_dump_us = 2200U;

    cfg->buzzer_enabled = true;
}

void aqua_engine_init(aqua_engine_t *eng)
{
    if (eng == NULL) {
        return;
    }
    memset(eng, 0, sizeof(*eng));
    aqua_config_set_defaults(&eng->cfg);
    ds18b20_init(&eng->ds18b20);
    ph_sensor_init(&eng->ph_sensor, &eng->cfg.ph_cal);
    eng->feeder.last_triggered_minute_key = -1;
    eng->feeder.feeds_day_key = -1;
    eng->light.phase = "off";
}

void aqua_engine_record_history(aqua_engine_t *eng, uint64_t epoch_s)
{
    if (eng == NULL) {
        return;
    }
    aqua_history_point_t *pt = &eng->history[eng->history_head];
    pt->timestamp_s = epoch_s;
    pt->temp_c      = eng->temp_valid ? eng->water_temp_c : -99.0f;
    pt->ph          = eng->ph_valid ? eng->water_ph : -1.0f;
    pt->heater_on   = eng->thermostat.heater_on ? 1U : 0U;
    pt->light_pct   = eng->light.brightness_pct;
    pt->pump_ma     = (uint16_t)((eng->pump.current_ma > 0.0f) ? eng->pump.current_ma : 0.0f);

    eng->history_head = (eng->history_head + 1U) % AQUA_HISTORY_MAX_POINTS;
    if (eng->history_count < AQUA_HISTORY_MAX_POINTS) {
        eng->history_count++;
    }
    eng->last_history_s = epoch_s;
}

void aqua_engine_manual_feed(aqua_engine_t *eng, uint8_t portions,
                             uint64_t now_ms, uint64_t epoch_s)
{
    if (eng == NULL) {
        return;
    }
    aqua_feeder_trigger(&eng->feeder, portions, now_ms, epoch_s);
    if (eng->cfg.pump_pause_on_feed && eng->cfg.pump_feed_pause_s > 0U) {
        eng->pump.feed_pause_until_ms = now_ms + ((uint64_t)eng->cfg.pump_feed_pause_s * 1000ULL);
    }
}

void aqua_engine_step(aqua_engine_t *eng, uint64_t now_ms, uint64_t epoch_s,
                      int32_t day_of_year, uint16_t minute_of_day, bool time_valid)
{
    if (eng == NULL) {
        return;
    }

    /* 1. Read DS18B20 temperature (non-blocking 750ms cycle) */
    if (!eng->ds18b20.conv_in_progress) {
        (void)ds18b20_start_conversion(&eng->ds18b20);
    } else if (now_ms >= eng->ds18b20.conv_started_ms + 750ULL) {
        float t = 0.0f;
        if (ds18b20_read_temperature(&eng->ds18b20, &t) == AQUA_OK) {
            eng->water_temp_c = t;
            eng->temp_valid = true;
        } else {
            eng->temp_valid = eng->ds18b20.valid;
        }
        (void)ds18b20_start_conversion(&eng->ds18b20);
    }

    /* 2. Read pH sensor with temperature compensation */
    float comp_temp = eng->temp_valid ? eng->water_temp_c : 25.0f;
    float ph_val = 0.0f;
    if (ph_sensor_read(&eng->ph_sensor, comp_temp, &ph_val) == AQUA_OK) {
        eng->water_ph = ph_val;
        eng->ph_valid = true;
    } else {
        eng->ph_valid = eng->ph_sensor.valid;
    }

    /* 3. Read pump shunt current via INA180A1 (20V/V * 0.05 Ohm = 1.0 mV/mA) */
    uint32_t isense_mv = 0;
    float pump_ma = eng->pump.current_ma;
    if (aqua_hal_read_pump_isense_mv(&isense_mv) == AQUA_OK) {
        pump_ma = (float)isense_mv; /* 1.0 mV == 1.0 mA */
    }

    /* 4. Execute sub-controllers */
    aqua_thermostat_step(&eng->thermostat, &eng->cfg, eng->water_temp_c, eng->temp_valid, now_ms);
    aqua_feeder_step(&eng->feeder, &eng->cfg, day_of_year, minute_of_day, time_valid, now_ms, epoch_s);
    aqua_pump_step(&eng->pump, &eng->cfg, pump_ma, now_ms);
    aqua_light_step(&eng->light, &eng->cfg, minute_of_day);
    aqua_alarm_step(&eng->alarms, &eng->cfg,
                    eng->water_temp_c, eng->temp_valid,
                    eng->water_ph, eng->ph_valid,
                    eng->pump.fault, epoch_s);

    /* 5. Update top-row transparent-lid status LEDs (LED2..LED5; LED6 driven by alarm_mgr) */
    aqua_hal_set_status_led(AQUA_LED_WIFI, eng->net.wifi_connected);
    aqua_hal_set_status_led(AQUA_LED_HEATER, eng->thermostat.heater_on);
    aqua_hal_set_status_led(AQUA_LED_PUMP, eng->pump.pump_on);
    aqua_hal_set_status_led(AQUA_LED_LIGHT, eng->light.brightness_pct > 0U);

    /* 6. Record 5-minute history ring buffer */
    if (eng->history_count == 0U ||
        (epoch_s >= eng->last_history_s && (epoch_s - eng->last_history_s) >= 300ULL)) {
        aqua_engine_record_history(eng, epoch_s);
    }
}

/* =========================================================================
 * Lightweight Zero-Dependency JSON Serialization & Partial Config Parser
 * ========================================================================= */
static const char *pump_fault_str(aqua_pump_fault_t f)
{
    switch (f) {
        case AQUA_PUMP_OK:                return "ok";
        case AQUA_PUMP_FAULT_DRY_RUN:     return "dry_run";
        case AQUA_PUMP_FAULT_OVERCURRENT: return "overcurrent";
        case AQUA_PUMP_FAULT_STUCK_ON:    return "stuck_on";
    }
    return "unknown";
}

static const char *feeder_phase_str(aqua_feeder_phase_t p)
{
    switch (p) {
        case AQUA_FEED_IDLE:         return "idle";
        case AQUA_FEED_MOVING_DUMP:  return "dumping";
        case AQUA_FEED_HOLDING_DUMP: return "holding";
        case AQUA_FEED_RETURNING:    return "returning";
    }
    return "idle";
}

size_t aqua_engine_status_json(const aqua_engine_t *eng, uint64_t epoch_s,
                               uint64_t uptime_s, char *buf, size_t buf_len)
{
    if (eng == NULL || buf == NULL || buf_len == 0U) {
        return 0U;
    }
    int n = snprintf(
        buf, buf_len,
        "{"
        "\"fw_version\":\"1.0.0\","
        "\"hw_rev\":\"RevA-80x60\","
        "\"epoch_s\":%llu,"
        "\"uptime_s\":%llu,"
        "\"sensors\":{"
          "\"temp_c\":%.2f,"
          "\"temp_valid\":%s,"
          "\"ph\":%.2f,"
          "\"ph_mv\":%.1f,"
          "\"ph_valid\":%s,"
          "\"pump_ma\":%.1f"
        "},"
        "\"actuators\":{"
          "\"heater_on\":%s,"
          "\"heater_cutoff\":%s,"
          "\"pump_on\":%s,"
          "\"pump_fault\":\"%s\","
          "\"light_pct\":%u,"
          "\"light_pwm\":%u,"
          "\"light_phase\":\"%s\","
          "\"feeder_phase\":\"%s\","
          "\"feeds_today\":%lu,"
          "\"last_feed_epoch\":%llu"
        "},"
        "\"network\":{"
          "\"wifi_connected\":%s,"
          "\"ap_mode\":%s,"
          "\"ssid\":\"%s\","
          "\"ip\":\"%s\","
          "\"rssi_dbm\":%d,"
          "\"ntp_synced\":%s"
        "},"
        "\"alarms\":{"
          "\"active_mask\":%lu,"
          "\"acknowledged_mask\":%lu,"
          "\"unacked\":%s"
        "}"
        "}",
        (unsigned long long)epoch_s,
        (unsigned long long)uptime_s,
        (double)eng->water_temp_c,
        eng->temp_valid ? "true" : "false",
        (double)eng->water_ph,
        (double)eng->ph_sensor.last_mv,
        eng->ph_valid ? "true" : "false",
        (double)eng->pump.current_ma,
        eng->thermostat.heater_on ? "true" : "false",
        eng->thermostat.safety_cutoff ? "true" : "false",
        eng->pump.pump_on ? "true" : "false",
        pump_fault_str(eng->pump.fault),
        (unsigned)eng->light.brightness_pct,
        (unsigned)eng->light.pwm_duty_12bit,
        eng->light.phase ? eng->light.phase : "off",
        feeder_phase_str(eng->feeder.phase),
        (unsigned long)eng->feeder.feeds_today,
        (unsigned long long)eng->feeder.last_feed_epoch,
        eng->net.wifi_connected ? "true" : "false",
        eng->net.ap_mode ? "true" : "false",
        eng->net.ssid,
        eng->net.ip_addr,
        (int)eng->net.rssi_dbm,
        eng->net.ntp_synced ? "true" : "false",
        (unsigned long)eng->alarms.active_mask,
        (unsigned long)eng->alarms.acknowledged_mask,
        ((eng->alarms.active_mask & ~eng->alarms.acknowledged_mask) != 0U) ? "true" : "false"
    );
    return (n > 0) ? ((size_t)n < buf_len ? (size_t)n : buf_len - 1U) : 0U;
}

size_t aqua_engine_history_json(const aqua_engine_t *eng, char *buf, size_t buf_len)
{
    if (eng == NULL || buf == NULL || buf_len < 32U) {
        return 0U;
    }
    size_t pos = (size_t)snprintf(buf, buf_len, "{\"count\":%u,\"points\":[",
                                  (unsigned)eng->history_count);
    size_t start = (eng->history_head + AQUA_HISTORY_MAX_POINTS - eng->history_count) % AQUA_HISTORY_MAX_POINTS;
    for (size_t i = 0; i < eng->history_count; ++i) {
        const aqua_history_point_t *pt = &eng->history[(start + i) % AQUA_HISTORY_MAX_POINTS];
        int rem = (pos < buf_len) ? (int)(buf_len - pos) : 0;
        if (rem < 96) {
            break;
        }
        int written = snprintf(buf + pos, (size_t)rem,
                               "%s{\"t\":%llu,\"temp\":%.2f,\"ph\":%.2f,\"heat\":%u,\"light\":%u,\"pump_ma\":%u}",
                               (i > 0U) ? "," : "",
                               (unsigned long long)pt->timestamp_s,
                               (double)pt->temp_c,
                               (double)pt->ph,
                               (unsigned)pt->heater_on,
                               (unsigned)pt->light_pct,
                               (unsigned)pt->pump_ma);
        if (written > 0 && (size_t)written < (size_t)rem) {
            pos += (size_t)written;
        } else {
            break;
        }
    }
    if (pos + 3U < buf_len) {
        buf[pos++] = ']';
        buf[pos++] = '}';
        buf[pos] = '\0';
    }
    return pos;
}

size_t aqua_engine_config_json(const aqua_engine_t *eng, char *buf, size_t buf_len)
{
    if (eng == NULL || buf == NULL || buf_len == 0U) {
        return 0U;
    }
    const aqua_config_t *c = &eng->cfg;
    int n = snprintf(
        buf, buf_len,
        "{"
        "\"temp_target_c\":%.2f,"
        "\"temp_hysteresis_c\":%.2f,"
        "\"temp_alarm_hi_c\":%.2f,"
        "\"temp_alarm_lo_c\":%.2f,"
        "\"temp_critical_max_c\":%.2f,"
        "\"heater_override\":%d,"
        "\"ph_alarm_lo\":%.2f,"
        "\"ph_alarm_hi\":%.2f,"
        "\"ph_cal\":{\"neutral_ph\":%.2f,\"neutral_mv\":%.1f,\"slope_mv\":%.2f},"
        "\"pump_enabled\":%s,"
        "\"pump_override\":%d,"
        "\"pump_min_ma\":%.1f,"
        "\"pump_max_ma\":%.1f,"
        "\"pump_pause_on_feed\":%s,"
        "\"light_schedule_enabled\":%s,"
        "\"light_on_min\":%u,"
        "\"light_off_min\":%u,"
        "\"light_ramp_min\":%u,"
        "\"light_max_pct\":%u,"
        "\"light_override\":%d,"
        "\"light_manual_pct\":%u,"
        "\"buzzer_enabled\":%s,"
        "\"feed_slots\":["
          "{\"enabled\":%s,\"hour\":%u,\"minute\":%u,\"portions\":%u},"
          "{\"enabled\":%s,\"hour\":%u,\"minute\":%u,\"portions\":%u},"
          "{\"enabled\":%s,\"hour\":%u,\"minute\":%u,\"portions\":%u},"
          "{\"enabled\":%s,\"hour\":%u,\"minute\":%u,\"portions\":%u}"
        "]"
        "}",
        (double)c->temp_target_c, (double)c->temp_hysteresis_c,
        (double)c->temp_alarm_hi_c, (double)c->temp_alarm_lo_c,
        (double)c->temp_critical_max_c, (int)c->heater_override,
        (double)c->ph_alarm_lo, (double)c->ph_alarm_hi,
        (double)c->ph_cal.neutral_ph, (double)c->ph_cal.neutral_mv, (double)c->ph_cal.slope_mv_per_ph_25c,
        c->pump_enabled ? "true" : "false", (int)c->pump_override,
        (double)c->pump_min_ma, (double)c->pump_max_ma,
        c->pump_pause_on_feed ? "true" : "false",
        c->light_schedule_enabled ? "true" : "false",
        (unsigned)c->light_on_min, (unsigned)c->light_off_min,
        (unsigned)c->light_ramp_min, (unsigned)c->light_max_pct,
        (int)c->light_override, (unsigned)c->light_manual_pct,
        c->buzzer_enabled ? "true" : "false",
        c->feed_slots[0].enabled ? "true" : "false", c->feed_slots[0].hour, c->feed_slots[0].minute, c->feed_slots[0].portions,
        c->feed_slots[1].enabled ? "true" : "false", c->feed_slots[1].hour, c->feed_slots[1].minute, c->feed_slots[1].portions,
        c->feed_slots[2].enabled ? "true" : "false", c->feed_slots[2].hour, c->feed_slots[2].minute, c->feed_slots[2].portions,
        c->feed_slots[3].enabled ? "true" : "false", c->feed_slots[3].hour, c->feed_slots[3].minute, c->feed_slots[3].portions
    );
    return (n > 0) ? ((size_t)n < buf_len ? (size_t)n : buf_len - 1U) : 0U;
}

size_t aqua_engine_alarms_json(const aqua_engine_t *eng, char *buf, size_t buf_len)
{
    if (eng == NULL || buf == NULL || buf_len < 64U) {
        return 0U;
    }
    const aqua_alarm_state_t *a = &eng->alarms;
    size_t pos = (size_t)snprintf(
        buf, buf_len,
        "{\"active_mask\":%lu,\"acknowledged_mask\":%lu,\"active\":[",
        (unsigned long)a->active_mask, (unsigned long)a->acknowledged_mask);

    bool first = true;
    for (unsigned bit = 0; bit < 10U; ++bit) {
        uint32_t flag = (1U << bit);
        if ((a->active_mask & flag) != 0U) {
            int rem = (pos < buf_len) ? (int)(buf_len - pos) : 0;
            if (rem < 40) {
                break;
            }
            int w = snprintf(buf + pos, (size_t)rem, "%s\"%s\"",
                             first ? "" : ",", aqua_alarm_name(flag));
            if (w > 0 && (size_t)w < (size_t)rem) {
                pos += (size_t)w;
                first = false;
            }
        }
    }

    int rem = (pos < buf_len) ? (int)(buf_len - pos) : 0;
    int w = snprintf(buf + pos, (size_t)rem, "],\"log\":[");
    if (w > 0 && (size_t)w < (size_t)rem) {
        pos += (size_t)w;
    }

    size_t start = (a->log_head + AQUA_ALARM_LOG_CAPACITY - a->log_count) % AQUA_ALARM_LOG_CAPACITY;
    for (size_t i = 0; i < a->log_count; ++i) {
        /* Most recent first */
        size_t idx = (start + a->log_count - 1U - i) % AQUA_ALARM_LOG_CAPACITY;
        const aqua_alarm_event_t *ev = &a->log[idx];
        rem = (pos < buf_len) ? (int)(buf_len - pos) : 0;
        if (rem < 140) {
            break;
        }
        w = snprintf(buf + pos, (size_t)rem,
                     "%s{\"t\":%llu,\"code\":\"%s\",\"severity\":%d,\"active\":%s,\"msg\":\"%s\"}",
                     (i > 0U) ? "," : "",
                     (unsigned long long)ev->timestamp_s,
                     aqua_alarm_name(ev->code),
                     (int)ev->severity,
                     ev->active ? "true" : "false",
                     ev->message);
        if (w > 0 && (size_t)w < (size_t)rem) {
            pos += (size_t)w;
        } else {
            break;
        }
    }

    if (pos + 3U < buf_len) {
        buf[pos++] = ']';
        buf[pos++] = '}';
        buf[pos] = '\0';
    }
    return pos;
}

static bool json_find_float(const char *json, const char *key, float *out)
{
    char pat[48];
    snprintf(pat, sizeof(pat), "\"%s\"", key);
    const char *p = strstr(json, pat);
    if (p == NULL) {
        return false;
    }
    p += strlen(pat);
    while (*p != '\0' && (*p == ' ' || *p == '\t' || *p == ':')) {
        ++p;
    }
    char *endp = NULL;
    float v = strtof(p, &endp);
    if (endp == p) {
        return false;
    }
    *out = v;
    return true;
}

static bool json_find_int(const char *json, const char *key, int *out)
{
    char pat[48];
    snprintf(pat, sizeof(pat), "\"%s\"", key);
    const char *p = strstr(json, pat);
    if (p == NULL) {
        return false;
    }
    p += strlen(pat);
    while (*p != '\0' && (*p == ' ' || *p == '\t' || *p == ':')) {
        ++p;
    }
    char *endp = NULL;
    long v = strtol(p, &endp, 10);
    if (endp == p) {
        return false;
    }
    *out = (int)v;
    return true;
}

static bool json_find_bool(const char *json, const char *key, bool *out)
{
    char pat[48];
    snprintf(pat, sizeof(pat), "\"%s\"", key);
    const char *p = strstr(json, pat);
    if (p == NULL) {
        return false;
    }
    p += strlen(pat);
    while (*p != '\0' && (*p == ' ' || *p == '\t' || *p == ':')) {
        ++p;
    }
    if (strncmp(p, "true", 4) == 0) {
        *out = true;
        return true;
    }
    if (strncmp(p, "false", 5) == 0) {
        *out = false;
        return true;
    }
    return false;
}

bool aqua_engine_apply_config_json(aqua_engine_t *eng, const char *json)
{
    if (eng == NULL || json == NULL) {
        return false;
    }
    bool changed = false;
    float fv = 0.0f;
    int iv = 0;
    bool bv = false;

    if (json_find_float(json, "temp_target_c", &fv) && fv >= 15.0f && fv <= 34.0f) {
        eng->cfg.temp_target_c = fv;
        changed = true;
    }
    if (json_find_float(json, "temp_hysteresis_c", &fv) && fv >= 0.1f && fv <= 3.0f) {
        eng->cfg.temp_hysteresis_c = fv;
        changed = true;
    }
    if (json_find_float(json, "temp_alarm_hi_c", &fv) && fv >= 20.0f && fv <= 40.0f) {
        eng->cfg.temp_alarm_hi_c = fv;
        changed = true;
    }
    if (json_find_float(json, "temp_alarm_lo_c", &fv) && fv >= 5.0f && fv <= 30.0f) {
        eng->cfg.temp_alarm_lo_c = fv;
        changed = true;
    }
    if (json_find_float(json, "temp_critical_max_c", &fv) && fv >= 28.0f && fv <= 42.0f) {
        eng->cfg.temp_critical_max_c = fv;
        changed = true;
    }
    if (json_find_int(json, "heater_override", &iv) && iv >= 0 && iv <= 2) {
        eng->cfg.heater_override = (aqua_override_mode_t)iv;
        changed = true;
    }
    if (json_find_float(json, "ph_alarm_lo", &fv) && fv >= 4.0f && fv <= 9.0f) {
        eng->cfg.ph_alarm_lo = fv;
        changed = true;
    }
    if (json_find_float(json, "ph_alarm_hi", &fv) && fv >= 5.0f && fv <= 10.0f) {
        eng->cfg.ph_alarm_hi = fv;
        changed = true;
    }
    if (json_find_bool(json, "pump_enabled", &bv)) {
        eng->cfg.pump_enabled = bv;
        changed = true;
    }
    if (json_find_int(json, "pump_override", &iv) && iv >= 0 && iv <= 2) {
        eng->cfg.pump_override = (aqua_override_mode_t)iv;
        changed = true;
    }
    if (json_find_bool(json, "pump_pause_on_feed", &bv)) {
        eng->cfg.pump_pause_on_feed = bv;
        changed = true;
    }
    if (json_find_bool(json, "light_schedule_enabled", &bv)) {
        eng->cfg.light_schedule_enabled = bv;
        changed = true;
    }
    if (json_find_int(json, "light_on_min", &iv) && iv >= 0 && iv < 1440) {
        eng->cfg.light_on_min = (uint16_t)iv;
        changed = true;
    }
    if (json_find_int(json, "light_off_min", &iv) && iv >= 0 && iv < 1440) {
        eng->cfg.light_off_min = (uint16_t)iv;
        changed = true;
    }
    if (json_find_int(json, "light_ramp_min", &iv) && iv >= 0 && iv <= 180) {
        eng->cfg.light_ramp_min = (uint16_t)iv;
        changed = true;
    }
    if (json_find_int(json, "light_max_pct", &iv) && iv >= 0 && iv <= 100) {
        eng->cfg.light_max_pct = (uint8_t)iv;
        changed = true;
    }
    if (json_find_int(json, "light_override", &iv) && iv >= 0 && iv <= 2) {
        eng->cfg.light_override = (aqua_override_mode_t)iv;
        changed = true;
    }
    if (json_find_int(json, "light_manual_pct", &iv) && iv >= 0 && iv <= 100) {
        eng->cfg.light_manual_pct = (uint8_t)iv;
        changed = true;
    }
    if (json_find_bool(json, "buzzer_enabled", &bv)) {
        eng->cfg.buzzer_enabled = bv;
        changed = true;
    }

    /* Parse optional feed_slots array: [{enabled, hour, minute, portions}, ...] */
    const char *fs = strstr(json, "\"feed_slots\"");
    if (fs != NULL) {
        const char *arr = strchr(fs, '[');
        if (arr != NULL) {
            const char *cur = arr + 1;
            for (size_t i = 0; i < AQUA_FEED_SLOTS_MAX; ++i) {
                const char *obj_start = strchr(cur, '{');
                if (obj_start == NULL) {
                    break;
                }
                const char *obj_end = strchr(obj_start, '}');
                if (obj_end == NULL) {
                    break;
                }
                char slice[160];
                size_t len = (size_t)(obj_end - obj_start + 1);
                if (len >= sizeof(slice)) {
                    len = sizeof(slice) - 1U;
                }
                memcpy(slice, obj_start, len);
                slice[len] = '\0';

                if (json_find_bool(slice, "enabled", &bv)) {
                    eng->cfg.feed_slots[i].enabled = bv;
                    changed = true;
                }
                if (json_find_int(slice, "hour", &iv) && iv >= 0 && iv <= 23) {
                    eng->cfg.feed_slots[i].hour = (uint8_t)iv;
                    changed = true;
                }
                if (json_find_int(slice, "minute", &iv) && iv >= 0 && iv <= 59) {
                    eng->cfg.feed_slots[i].minute = (uint8_t)iv;
                    changed = true;
                }
                if (json_find_int(slice, "portions", &iv) && iv >= 1 && iv <= 3) {
                    eng->cfg.feed_slots[i].portions = (uint8_t)iv;
                    changed = true;
                }
                cur = obj_end + 1;
            }
        }
    }

    return changed;
}
