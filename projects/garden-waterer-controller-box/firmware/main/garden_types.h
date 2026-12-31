#pragma once

#include <stdbool.h>
#include <stdint.h>
#include <time.h>

#ifdef __cplusplus
extern "C" {
#endif

#define GROW02_FW_VERSION         "1.0.0"
#define GROW02_MAX_ZONES          4
#define GROW02_SCHEDULES_PER_ZONE 2
#define GROW02_MAX_HISTORY        64
#define GROW02_ZONE_NAME_LEN      32
#define GROW02_CONFIG_MAGIC       0x47523032u /* "GR02" */
#define GROW02_CONFIG_VERSION     1u
#define GROW02_MIN_VALID_EPOCH    1735689600ll /* 2025-01-01T00:00:00Z */

typedef enum {
    GARDEN_MODE_AUTO = 0,
    GARDEN_MODE_MANUAL = 1
} garden_mode_t;

typedef enum {
    ZONE_STRAT_MOISTURE_ONLY = 0,
    ZONE_STRAT_SCHEDULE_ONLY = 1,
    ZONE_STRAT_HYBRID = 2
} zone_strategy_t;

typedef enum {
    TRIG_NONE = 0,
    TRIG_MANUAL = 1,
    TRIG_SCHEDULE = 2,
    TRIG_MOISTURE = 3,
    TRIG_HYBRID = 4,
    TRIG_EMERGENCY_DRY = 5
} trigger_source_t;

typedef enum {
    HIST_COMPLETED = 0,
    HIST_STOPPED_MANUAL = 1,
    HIST_STOPPED_MOISTURE = 2,
    HIST_STOPPED_TIMEOUT = 3,
    HIST_SKIPPED_WET = 4,
    HIST_SKIPPED_RAIN = 5,
    HIST_ABORTED_LOWBAT = 6,
    HIST_ABORTED_SENSOR_FAULT = 7
} history_result_t;

typedef struct {
    bool enabled;
    uint8_t days_mask;     /* bit0=Sun, bit1=Mon ... bit6=Sat (0x7F = daily) */
    uint8_t hour;          /* 0..23 */
    uint8_t minute;        /* 0..59 */
    uint16_t duration_sec; /* 10..3600 */
} zone_schedule_t;

typedef struct {
    uint8_t id; /* 1..4 */
    bool enabled;
    char name[GROW02_ZONE_NAME_LEN];
    zone_strategy_t strategy;
    uint8_t moisture_low_pct;  /* Start watering below this % (5..95) */
    uint8_t moisture_high_pct; /* Stop watering at/above this % (10..100) */
    uint8_t emergency_low_pct; /* Emergency drought override in HYBRID mode (0 = off) */
    uint16_t max_run_sec;      /* Safety ceiling per watering run (10..3600) */
    uint32_t cooldown_sec;     /* Min interval between automatic runs (0..86400) */
    bool rain_skip;            /* Skip auto watering when RAIN_SENSE is active */
    uint16_t dry_mv;           /* Capacitive sensor mV in dry air (default 2650) */
    uint16_t wet_mv;           /* Capacitive sensor mV in water (default 1150) */
    zone_schedule_t schedules[GROW02_SCHEDULES_PER_ZONE];
} zone_config_t;

typedef struct {
    bool deep_sleep_enabled;
    uint32_t wake_interval_sec;      /* 60..86400 */
    uint32_t web_window_sec;         /* 60..3600 */
    uint16_t low_bat_cutoff_mv;      /* 9000..13000 */
    uint32_t wifi_sync_interval_sec; /* 1800..86400 */
    bool valve_active_high;          /* true = MOSFET board, false = opto-relay */
    uint8_t max_concurrent_valves;   /* 1..4 */
} power_config_t;

typedef struct {
    uint32_t magic;
    uint16_t version;
    garden_mode_t mode;
    char tz[48];
    char ntp_primary[64];
    char ntp_secondary[64];
    char wifi_ssid[33];
    char wifi_pass[65];
    power_config_t power;
    zone_config_t zones[GROW02_MAX_ZONES];
} garden_config_t;

typedef struct {
    uint8_t moisture_pct;
    uint16_t raw_mv;
    bool sensor_fault;
    bool valve_open;
    bool queued;
    trigger_source_t active_trigger;
    trigger_source_t queued_trigger;
    uint16_t queued_duration_sec;
    int64_t open_since_epoch;
    uint32_t open_since_uptime;
    uint16_t target_duration_sec;
    uint16_t remaining_sec;
    uint8_t moisture_at_start;
    int64_t last_watered_epoch;
    uint32_t last_watered_uptime;
    int64_t last_sched_fired[GROW02_SCHEDULES_PER_ZONE];
} zone_runtime_t;

typedef struct {
    int64_t timestamp;
    uint8_t zone_id;
    uint8_t trigger; /* trigger_source_t */
    uint8_t result;  /* history_result_t */
    uint8_t moisture_before;
    uint8_t moisture_after;
    uint16_t duration_sec;
    uint16_t vbat_mv;
} history_entry_t;

typedef struct {
    uint16_t vbat_mv;
    uint8_t vbat_pct;
    bool rain_detected;
    bool time_synced;
    bool wifi_connected;
    bool ap_mode;
    int8_t wifi_rssi;
    char ip_str[16];
    uint32_t uptime_sec;
    int64_t epoch;
    uint32_t stay_awake_until_uptime;
    char wake_reason[24];
} system_telemetry_t;

const char *garden_mode_to_str(garden_mode_t mode);
const char *zone_strategy_to_str(zone_strategy_t strat);
const char *trigger_source_to_str(trigger_source_t trig);
const char *history_result_to_str(history_result_t res);

#ifdef __cplusplus
}
#endif
