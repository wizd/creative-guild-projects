#include "config_store.h"
#include "board_pins.h"

#include <stdio.h>
#include <string.h>

#ifdef GROW02_HOST_TEST
#include "esp_mocks.h"
#else
#include "esp_log.h"
#include "nvs.h"
#include "nvs_flash.h"
#endif

#ifndef GROW02_HOST_TEST
static const char *TAG = "config_store";
#endif
static const char *NVS_NS = "grow02";
static const char *NVS_KEY_CFG = "cfg_v1";

const char *garden_mode_to_str(garden_mode_t mode) {
    return (mode == GARDEN_MODE_MANUAL) ? "manual" : "auto";
}

const char *zone_strategy_to_str(zone_strategy_t strat) {
    switch (strat) {
        case ZONE_STRAT_MOISTURE_ONLY: return "moisture";
        case ZONE_STRAT_SCHEDULE_ONLY: return "schedule";
        case ZONE_STRAT_HYBRID:        return "hybrid";
        default:                       return "hybrid";
    }
}

const char *trigger_source_to_str(trigger_source_t trig) {
    switch (trig) {
        case TRIG_MANUAL:        return "manual";
        case TRIG_SCHEDULE:      return "schedule";
        case TRIG_MOISTURE:      return "moisture";
        case TRIG_HYBRID:        return "hybrid";
        case TRIG_EMERGENCY_DRY: return "emergency_dry";
        default:                 return "none";
    }
}

const char *history_result_to_str(history_result_t res) {
    switch (res) {
        case HIST_COMPLETED:            return "completed";
        case HIST_STOPPED_MANUAL:       return "stopped_manual";
        case HIST_STOPPED_MOISTURE:     return "stopped_moisture";
        case HIST_STOPPED_TIMEOUT:      return "timeout";
        case HIST_SKIPPED_WET:          return "skipped_wet";
        case HIST_SKIPPED_RAIN:         return "skipped_rain";
        case HIST_ABORTED_LOWBAT:       return "aborted_lowbat";
        case HIST_ABORTED_SENSOR_FAULT: return "sensor_fault";
        default:                        return "unknown";
    }
}

static uint32_t clamp_u32(uint32_t v, uint32_t lo, uint32_t hi) {
    if (v < lo) return lo;
    if (v > hi) return hi;
    return v;
}

void config_store_set_defaults(garden_config_t *cfg) {
    if (!cfg) return;
    memset(cfg, 0, sizeof(*cfg));

    cfg->magic = GROW02_CONFIG_MAGIC;
    cfg->version = GROW02_CONFIG_VERSION;
    cfg->mode = GARDEN_MODE_AUTO;

    snprintf(cfg->tz, sizeof(cfg->tz), "%s", CONFIG_GROW02_DEFAULT_TZ);
    snprintf(cfg->ntp_primary, sizeof(cfg->ntp_primary), "%s", CONFIG_GROW02_NTP_SERVER_PRIMARY);
    snprintf(cfg->ntp_secondary, sizeof(cfg->ntp_secondary), "%s", CONFIG_GROW02_NTP_SERVER_SECONDARY);

#ifdef CONFIG_GROW02_DEEP_SLEEP_DEFAULT_ENABLE
    cfg->power.deep_sleep_enabled = true;
#else
    cfg->power.deep_sleep_enabled = false;
#endif
    cfg->power.wake_interval_sec = CONFIG_GROW02_WAKE_INTERVAL_SEC;
    cfg->power.web_window_sec = CONFIG_GROW02_WEB_WINDOW_SEC;
    cfg->power.low_bat_cutoff_mv = CONFIG_GROW02_LOW_BAT_CUTOFF_MV;
    cfg->power.wifi_sync_interval_sec = 21600; /* 6 hours */
    cfg->power.valve_active_high = (CONFIG_GROW02_VALVE_ACTIVE_HIGH != 0);
    cfg->power.max_concurrent_valves = CONFIG_GROW02_MAX_CONCURRENT_VALVES;

    static const char *default_names[GROW02_MAX_ZONES] = {
        "Zone 1 - 前院草坪",
        "Zone 2 - 阳台蔬果",
        "Zone 3 - 花架盆栽",
        "Zone 4 - 扩展滴灌"
    };

    for (int i = 0; i < GROW02_MAX_ZONES; i++) {
        zone_config_t *z = &cfg->zones[i];
        z->id = (uint8_t)(i + 1);
        z->enabled = (i < CONFIG_GROW02_DEFAULT_ACTIVE_ZONES);
        snprintf(z->name, sizeof(z->name), "%s", default_names[i]);
        z->strategy = ZONE_STRAT_HYBRID;
        z->moisture_low_pct = 35;
        z->moisture_high_pct = 65;
        z->emergency_low_pct = 18;
        z->max_run_sec = 600;
        z->cooldown_sec = 3600;
        z->rain_skip = true;
        z->dry_mv = 2650;
        z->wet_mv = 1150;

        /* Slot 0: Morning watering 07:00 + 15min stagger per zone */
        z->schedules[0].enabled = true;
        z->schedules[0].days_mask = 0x7F; /* Daily */
        z->schedules[0].hour = 7;
        z->schedules[0].minute = (uint8_t)(i * 15);
        z->schedules[0].duration_sec = 180;

        /* Slot 1: Evening watering 18:30 (disabled by default) */
        z->schedules[1].enabled = false;
        z->schedules[1].days_mask = 0x7F;
        z->schedules[1].hour = 18;
        z->schedules[1].minute = (uint8_t)(30 + i * 5);
        z->schedules[1].duration_sec = 120;
    }
}

bool config_store_validate_and_clamp(garden_config_t *cfg) {
    if (!cfg) return false;
    bool modified = false;

    if (cfg->magic != GROW02_CONFIG_MAGIC || cfg->version != GROW02_CONFIG_VERSION) {
        config_store_set_defaults(cfg);
        return true;
    }

    if (cfg->mode != GARDEN_MODE_AUTO && cfg->mode != GARDEN_MODE_MANUAL) {
        cfg->mode = GARDEN_MODE_AUTO;
        modified = true;
    }

    cfg->tz[sizeof(cfg->tz) - 1] = '\0';
    cfg->ntp_primary[sizeof(cfg->ntp_primary) - 1] = '\0';
    cfg->ntp_secondary[sizeof(cfg->ntp_secondary) - 1] = '\0';
    cfg->wifi_ssid[sizeof(cfg->wifi_ssid) - 1] = '\0';
    cfg->wifi_pass[sizeof(cfg->wifi_pass) - 1] = '\0';

    if (cfg->tz[0] == '\0') {
        snprintf(cfg->tz, sizeof(cfg->tz), "%s", CONFIG_GROW02_DEFAULT_TZ);
        modified = true;
    }
    if (cfg->ntp_primary[0] == '\0') {
        snprintf(cfg->ntp_primary, sizeof(cfg->ntp_primary), "%s", CONFIG_GROW02_NTP_SERVER_PRIMARY);
        modified = true;
    }

    uint32_t clamped = clamp_u32(cfg->power.wake_interval_sec, 60, 86400);
    if (clamped != cfg->power.wake_interval_sec) { cfg->power.wake_interval_sec = clamped; modified = true; }

    clamped = clamp_u32(cfg->power.web_window_sec, 60, 3600);
    if (clamped != cfg->power.web_window_sec) { cfg->power.web_window_sec = clamped; modified = true; }

    clamped = clamp_u32(cfg->power.low_bat_cutoff_mv, 9000, 13000);
    if (clamped != cfg->power.low_bat_cutoff_mv) { cfg->power.low_bat_cutoff_mv = (uint16_t)clamped; modified = true; }

    clamped = clamp_u32(cfg->power.wifi_sync_interval_sec, 1800, 86400);
    if (clamped != cfg->power.wifi_sync_interval_sec) { cfg->power.wifi_sync_interval_sec = clamped; modified = true; }

    clamped = clamp_u32(cfg->power.max_concurrent_valves, 1, GROW02_MAX_ZONES);
    if (clamped != cfg->power.max_concurrent_valves) { cfg->power.max_concurrent_valves = (uint8_t)clamped; modified = true; }

    for (int i = 0; i < GROW02_MAX_ZONES; i++) {
        zone_config_t *z = &cfg->zones[i];
        z->id = (uint8_t)(i + 1);
        z->name[sizeof(z->name) - 1] = '\0';
        if (z->name[0] == '\0') {
            snprintf(z->name, sizeof(z->name), "Zone %d", i + 1);
            modified = true;
        }
        if (z->strategy > ZONE_STRAT_HYBRID) {
            z->strategy = ZONE_STRAT_HYBRID;
            modified = true;
        }
        z->moisture_low_pct = (uint8_t)clamp_u32(z->moisture_low_pct, 5, 95);
        z->moisture_high_pct = (uint8_t)clamp_u32(z->moisture_high_pct, 10, 100);
        if (z->moisture_high_pct <= z->moisture_low_pct) {
            z->moisture_high_pct = (uint8_t)clamp_u32((uint32_t)z->moisture_low_pct + 10, 10, 100);
            modified = true;
        }
        if (z->emergency_low_pct >= z->moisture_low_pct) {
            z->emergency_low_pct = (z->moisture_low_pct > 10) ? (uint8_t)(z->moisture_low_pct - 10) : 0;
            modified = true;
        }
        z->max_run_sec = (uint16_t)clamp_u32(z->max_run_sec, 10, 3600);
        z->cooldown_sec = clamp_u32(z->cooldown_sec, 0, 86400);
        z->dry_mv = (uint16_t)clamp_u32(z->dry_mv, 1200, 3300);
        z->wet_mv = (uint16_t)clamp_u32(z->wet_mv, 200, 2800);
        if (z->dry_mv <= z->wet_mv + 100) {
            z->dry_mv = 2650;
            z->wet_mv = 1150;
            modified = true;
        }
        for (int s = 0; s < GROW02_SCHEDULES_PER_ZONE; s++) {
            zone_schedule_t *sc = &z->schedules[s];
            sc->days_mask &= 0x7Fu;
            if (sc->hour > 23) { sc->hour = 7; modified = true; }
            if (sc->minute > 59) { sc->minute = 0; modified = true; }
            sc->duration_sec = (uint16_t)clamp_u32(sc->duration_sec, 10, z->max_run_sec);
        }
    }
    return modified;
}

bool config_store_init(void) {
#ifdef GROW02_HOST_TEST
    return mock_nvs_init();
#else
    esp_err_t err = nvs_flash_init();
    if (err == ESP_ERR_NVS_NO_FREE_PAGES || err == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_LOGW(TAG, "Erasing NVS partition due to %s", esp_err_to_name(err));
        if (nvs_flash_erase() != ESP_OK) return false;
        err = nvs_flash_init();
    }
    return err == ESP_OK;
#endif
}

bool config_store_load(garden_config_t *cfg) {
    if (!cfg) return false;
#ifdef GROW02_HOST_TEST
    size_t sz = sizeof(*cfg);
    if (!mock_nvs_get_blob(NVS_NS, NVS_KEY_CFG, cfg, &sz) || sz != sizeof(*cfg)) {
        config_store_set_defaults(cfg);
        return false;
    }
    config_store_validate_and_clamp(cfg);
    return true;
#else
    nvs_handle_t h = 0;
    esp_err_t err = nvs_open(NVS_NS, NVS_READONLY, &h);
    if (err != ESP_OK) {
        ESP_LOGI(TAG, "No saved config (%s), loading defaults", esp_err_to_name(err));
        config_store_set_defaults(cfg);
        return false;
    }
    size_t sz = sizeof(*cfg);
    err = nvs_get_blob(h, NVS_KEY_CFG, cfg, &sz);
    nvs_close(h);
    if (err != ESP_OK || sz != sizeof(*cfg)) {
        ESP_LOGW(TAG, "Config blob mismatch/missing, resetting defaults");
        config_store_set_defaults(cfg);
        return false;
    }
    config_store_validate_and_clamp(cfg);
    return true;
#endif
}

bool config_store_save(const garden_config_t *cfg) {
    if (!cfg) return false;
    garden_config_t copy = *cfg;
    config_store_validate_and_clamp(&copy);
#ifdef GROW02_HOST_TEST
    return mock_nvs_set_blob(NVS_NS, NVS_KEY_CFG, &copy, sizeof(copy));
#else
    nvs_handle_t h = 0;
    esp_err_t err = nvs_open(NVS_NS, NVS_READWRITE, &h);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "nvs_open failed: %s", esp_err_to_name(err));
        return false;
    }
    err = nvs_set_blob(h, NVS_KEY_CFG, &copy, sizeof(copy));
    if (err == ESP_OK) {
        err = nvs_commit(h);
    }
    nvs_close(h);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "Failed to save config: %s", esp_err_to_name(err));
        return false;
    }
    return true;
#endif
}

bool config_store_factory_reset(garden_config_t *cfg) {
    if (!cfg) return false;
    config_store_set_defaults(cfg);
    return config_store_save(cfg);
}
