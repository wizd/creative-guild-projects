#ifndef MAILGUARD_SENSOR_FSM_H
#define MAILGUARD_SENSOR_FSM_H

#include "mailguard_protocol.h"
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    MG_WAKE_COLD_BOOT = 0,
    MG_WAKE_REED_EXT = 1,
    MG_WAKE_TIMER_HEARTBEAT = 2,
} mg_wake_reason_t;

typedef struct {
    uint16_t empty_distance_mm;    /* Baseline empty mailbox depth, e.g. 200mm */
    uint16_t delivery_delta_mm;    /* Minimum drop below baseline to declare parcel, e.g. 45mm */
    uint16_t hysteresis_mm;        /* Release hysteresis to avoid boundary chatter, e.g. 15mm */
    uint16_t min_valid_mm;         /* Minimum valid VL53L0X reading, e.g. 20mm */
    uint16_t max_valid_mm;         /* Maximum valid VL53L0X reading, e.g. 1200mm */
    uint16_t low_battery_mv;       /* 2x AA alkaline low-battery threshold, e.g. 2400mV */
    uint32_t heartbeat_interval_s; /* Deep-sleep periodic heartbeat, e.g. 21600s (6h) */
    bool use_tof_verification;     /* True: VL53L0X + reed; False: reed-only mode */
} mg_sensor_config_t;

/* Stored in ESP32-C3 RTC_DATA_ATTR to persist across deep sleep */
typedef struct {
    uint32_t seq;
    uint16_t baseline_mm;
    uint16_t last_distance_mm;
    bool parcel_present;
    bool low_battery_reported;
    bool calibrated;
} mg_sensor_rtc_state_t;

typedef struct {
    mg_event_type_t event_type;
    bool should_transmit;
    bool parcel_present;
    bool low_battery;
    bool sensor_fault;
    uint16_t filtered_distance_mm;
    uint8_t battery_pct;
    uint32_t next_sleep_s;
    mg_telemetry_t telemetry;
} mg_sensor_decision_t;

mg_sensor_config_t mg_sensor_default_config(void);
void mg_sensor_rtc_init(mg_sensor_rtc_state_t *rtc, uint16_t initial_baseline_mm);

uint8_t mg_battery_mv_to_pct(uint16_t battery_mv);
bool mg_filter_tof_samples(
    const uint16_t *samples,
    size_t count,
    uint16_t min_valid_mm,
    uint16_t max_valid_mm,
    uint16_t *out_median_mm
);

mg_sensor_decision_t mg_sensor_evaluate(
    const mg_sensor_config_t *cfg,
    mg_sensor_rtc_state_t *rtc,
    mg_wake_reason_t wake_reason,
    bool reed_open,
    const uint16_t *tof_samples,
    size_t tof_count,
    uint16_t battery_mv,
    int8_t rssi_dbm,
    uint32_t device_hash
);

double mg_estimate_battery_life_days(
    double capacity_mah,
    double sleep_ua,
    double active_ma,
    double active_ms_per_event,
    double events_per_day
);

#ifdef __cplusplus
}
#endif

#endif /* MAILGUARD_SENSOR_FSM_H */
