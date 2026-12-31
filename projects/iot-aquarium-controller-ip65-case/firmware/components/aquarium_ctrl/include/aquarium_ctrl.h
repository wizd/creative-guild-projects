#ifndef AQUARIUM_CTRL_H
#define AQUARIUM_CTRL_H

#include "aquarium_hal.h"
#include "ds18b20.h"
#include "ph_sensor.h"

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define AQUA_FEED_SLOTS_MAX        4U
#define AQUA_HISTORY_MAX_POINTS    288U
#define AQUA_ALARM_LOG_CAPACITY    32U

/* Alarm bitmask flags */
typedef enum {
    AQUA_ALARM_NONE              = 0,
    AQUA_ALARM_TEMP_HIGH         = (1U << 0),
    AQUA_ALARM_TEMP_LOW          = (1U << 1),
    AQUA_ALARM_TEMP_CRITICAL     = (1U << 2),
    AQUA_ALARM_TEMP_SENSOR_FAULT = (1U << 3),
    AQUA_ALARM_PH_HIGH           = (1U << 4),
    AQUA_ALARM_PH_LOW            = (1U << 5),
    AQUA_ALARM_PH_SENSOR_FAULT   = (1U << 6),
    AQUA_ALARM_PUMP_DRY_RUN      = (1U << 7),
    AQUA_ALARM_PUMP_OVERCURRENT  = (1U << 8),
    AQUA_ALARM_PUMP_STUCK_ON     = (1U << 9),
} aqua_alarm_flag_t;

typedef enum {
    AQUA_SEV_INFO = 0,
    AQUA_SEV_WARN = 1,
    AQUA_SEV_CRITICAL = 2
} aqua_severity_t;

typedef enum {
    AQUA_OVERRIDE_AUTO = 0,
    AQUA_OVERRIDE_FORCE_OFF = 1,
    AQUA_OVERRIDE_FORCE_ON = 2
} aqua_override_mode_t;

typedef struct {
    bool enabled;
    uint8_t hour;      /* 0..23 */
    uint8_t minute;    /* 0..59 */
    uint8_t portions;  /* 1..3 servo sweeps */
} aqua_feed_slot_t;

typedef struct {
    /* Thermostat */
    float temp_target_c;
    float temp_hysteresis_c;
    float temp_alarm_hi_c;
    float temp_alarm_lo_c;
    float temp_critical_max_c;
    uint32_t heater_min_on_s;
    uint32_t heater_min_off_s;
    aqua_override_mode_t heater_override;

    /* pH thresholds & calibration */
    float ph_alarm_lo;
    float ph_alarm_hi;
    ph_calibration_t ph_cal;

    /* Pump & current fault thresholds */
    bool pump_enabled;
    aqua_override_mode_t pump_override;
    float pump_min_ma;
    float pump_max_ma;
    float pump_off_leak_ma;
    uint32_t pump_startup_grace_s;
    bool pump_pause_on_feed;
    uint32_t pump_feed_pause_s;

    /* Lighting schedule */
    bool light_schedule_enabled;
    uint16_t light_on_min;     /* Minutes from 00:00 (0..1439) */
    uint16_t light_off_min;    /* Minutes from 00:00 (0..1439) */
    uint16_t light_ramp_min;   /* Sunrise/sunset fade minutes */
    uint8_t light_max_pct;     /* 0..100 */
    aqua_override_mode_t light_override;
    uint8_t light_manual_pct;  /* Used when light_override == FORCE_ON */

    /* Feeding schedule */
    aqua_feed_slot_t feed_slots[AQUA_FEED_SLOTS_MAX];
    uint16_t servo_rest_us;
    uint16_t servo_dump_us;

    /* Alarm options */
    bool buzzer_enabled;
} aqua_config_t;

typedef struct {
    bool heater_on;
    bool safety_cutoff;
    uint64_t last_switch_ms;
} aqua_thermostat_state_t;

typedef enum {
    AQUA_PUMP_OK = 0,
    AQUA_PUMP_FAULT_DRY_RUN = 1,
    AQUA_PUMP_FAULT_OVERCURRENT = 2,
    AQUA_PUMP_FAULT_STUCK_ON = 3
} aqua_pump_fault_t;

typedef struct {
    bool pump_on;
    float current_ma;
    aqua_pump_fault_t fault;
    uint64_t turned_on_ms;
    uint64_t feed_pause_until_ms;
    uint8_t fault_debounce;
} aqua_pump_state_t;

typedef struct {
    uint8_t brightness_pct;
    uint16_t pwm_duty_12bit;
    const char *phase; /* "off", "sunrise", "day", "sunset", "manual" */
} aqua_light_state_t;

typedef enum {
    AQUA_FEED_IDLE = 0,
    AQUA_FEED_MOVING_DUMP,
    AQUA_FEED_HOLDING_DUMP,
    AQUA_FEED_RETURNING
} aqua_feeder_phase_t;

typedef struct {
    aqua_feeder_phase_t phase;
    uint8_t remaining_portions;
    uint64_t phase_started_ms;
    int32_t last_triggered_minute_key; /* (day_of_year * 1440 + min) to prevent double fire */
    uint32_t feeds_today;
    int32_t feeds_day_key;
    uint64_t last_feed_epoch;
} aqua_feeder_state_t;

typedef struct {
    uint64_t timestamp_s;
    uint32_t code;
    aqua_severity_t severity;
    bool active;
    char message[96];
} aqua_alarm_event_t;

typedef struct {
    uint32_t active_mask;
    uint32_t acknowledged_mask;
    uint8_t debounce_counts[10];
    aqua_alarm_event_t log[AQUA_ALARM_LOG_CAPACITY];
    size_t log_head;
    size_t log_count;
} aqua_alarm_state_t;

typedef struct {
    uint64_t timestamp_s;
    float temp_c;
    float ph;
    uint8_t heater_on;
    uint8_t light_pct;
    uint16_t pump_ma;
} aqua_history_point_t;

typedef struct {
    bool wifi_connected;
    bool ap_mode;
    int8_t rssi_dbm;
    char ssid[33];
    char ip_addr[20];
    bool ntp_synced;
} aqua_net_status_t;

typedef struct {
    aqua_config_t cfg;
    ds18b20_ctx_t ds18b20;
    ph_sensor_ctx_t ph_sensor;
    aqua_thermostat_state_t thermostat;
    aqua_pump_state_t pump;
    aqua_light_state_t light;
    aqua_feeder_state_t feeder;
    aqua_alarm_state_t alarms;
    aqua_net_status_t net;

    float water_temp_c;
    bool temp_valid;
    float water_ph;
    bool ph_valid;

    aqua_history_point_t history[AQUA_HISTORY_MAX_POINTS];
    size_t history_head;
    size_t history_count;
    uint64_t last_history_s;
} aqua_engine_t;

/* Defaults & Lifecycle */
void aqua_config_set_defaults(aqua_config_t *cfg);
void aqua_engine_init(aqua_engine_t *eng);

/* Sub-controller APIs (directly unit-testable) */
void aqua_thermostat_step(aqua_thermostat_state_t *st, const aqua_config_t *cfg,
                          float temp_c, bool temp_valid, uint64_t now_ms);

void aqua_pump_step(aqua_pump_state_t *st, const aqua_config_t *cfg,
                    float current_ma, uint64_t now_ms);

void aqua_light_step(aqua_light_state_t *st, const aqua_config_t *cfg,
                     uint16_t minute_of_day);

void aqua_feeder_trigger(aqua_feeder_state_t *st, uint8_t portions,
                         uint64_t now_ms, uint64_t epoch_s);
void aqua_feeder_step(aqua_feeder_state_t *st, const aqua_config_t *cfg,
                      int32_t day_of_year, uint16_t minute_of_day,
                      bool time_valid, uint64_t now_ms, uint64_t epoch_s);

void aqua_alarm_step(aqua_alarm_state_t *st, const aqua_config_t *cfg,
                     float temp_c, bool temp_valid,
                     float ph, bool ph_valid,
                     aqua_pump_fault_t pump_fault,
                     uint64_t epoch_s);
void aqua_alarm_acknowledge(aqua_alarm_state_t *st);
const char *aqua_alarm_name(uint32_t flag);

/* Engine master tick (called periodically, e.g. every 1s) */
void aqua_engine_step(aqua_engine_t *eng, uint64_t now_ms, uint64_t epoch_s,
                      int32_t day_of_year, uint16_t minute_of_day, bool time_valid);

/* Trigger manual feed (also pauses pump if configured) */
void aqua_engine_manual_feed(aqua_engine_t *eng, uint8_t portions,
                             uint64_t now_ms, uint64_t epoch_s);

/* Push a telemetry point directly (useful for history seeding & tests) */
void aqua_engine_record_history(aqua_engine_t *eng, uint64_t epoch_s);

/* JSON serialization helpers (zero external dependencies) */
size_t aqua_engine_status_json(const aqua_engine_t *eng, uint64_t epoch_s,
                               uint64_t uptime_s, char *buf, size_t buf_len);
size_t aqua_engine_history_json(const aqua_engine_t *eng, char *buf, size_t buf_len);
size_t aqua_engine_config_json(const aqua_engine_t *eng, char *buf, size_t buf_len);
size_t aqua_engine_alarms_json(const aqua_engine_t *eng, char *buf, size_t buf_len);

/* Apply partial JSON config patch (returns true if at least one valid field updated) */
bool aqua_engine_apply_config_json(aqua_engine_t *eng, const char *json);

#ifdef __cplusplus
}
#endif

#endif /* AQUARIUM_CTRL_H */
