#ifndef AQUAGUARD_TYPES_H
#define AQUAGUARD_TYPES_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define AQUAGUARD_DEFAULT_HEARTBEAT_SEC     86400U  /* 24 hours */
#define AQUAGUARD_DEFAULT_FREEZE_TRIG_MC    3000    /* 3.0 C trigger */
#define AQUAGUARD_DEFAULT_FREEZE_CLEAR_MC   4500    /* 4.5 C hysteresis clear */
#define AQUAGUARD_DEFAULT_MUTE_SEC          900U    /* 15 minutes */
#define AQUAGUARD_WET_LOCKOUT_MS            2000U   /* Suppress splash touch for 2s */
#define AQUAGUARD_SELF_TEST_HOLD_MS         3000U   /* >=3s touch triggers self-test */
#define AQUAGUARD_MUTE_MIN_HOLD_MS          300U    /* Debounced valid mute press */
#define AQUAGUARD_LEAK_WAKE_BUDGET_MS       50U     /* Hardware comparator wake spec */

typedef enum {
    AG_BAT_2X_AAA_ALKALINE = 0,
    AG_BAT_1X_14500_LION   = 1,
} ag_battery_type_t;

typedef enum {
    AG_WAKE_COLD_BOOT      = 0,
    AG_WAKE_TIMER_HEARTBEAT = 1,
    AG_WAKE_LEAK_IRQ       = 2,
    AG_WAKE_TOUCH_PAD      = 3,
} ag_wake_reason_t;

typedef enum {
    AG_LEAK_NONE  = 0,
    AG_LEAK_FLOOR = 1,
    AG_LEAK_DRIP  = 2,
    AG_LEAK_BOTH  = 3,
} ag_leak_source_t;

typedef enum {
    AG_STATE_SLEEP          = 0,
    AG_STATE_HEARTBEAT      = 1,
    AG_STATE_LEAK_ALARM     = 2,
    AG_STATE_FREEZE_WARNING = 3,
    AG_STATE_MUTED          = 4,
    AG_STATE_SELF_TEST      = 5,
} ag_state_t;

typedef struct {
    int32_t  freeze_trigger_mc;   /* default 3000 mC (3.0 C) */
    int32_t  freeze_clear_mc;     /* default 4500 mC (4.5 C) */
    uint32_t heartbeat_sec;       /* default 86400 s */
    uint32_t mute_duration_sec;   /* default 900 s */
    ag_battery_type_t battery_type;
} ag_config_t;

typedef struct {
    ag_wake_reason_t wake_reason;
    bool     floor_probe_wet;
    bool     drip_probe_wet;
    uint32_t wake_latency_ms;
    bool     touch_pressed;
    uint32_t touch_hold_ms;
    uint32_t ms_since_leak_edge;
    int32_t  temp_mc;             /* milli-Celsius */
    int32_t  humidity_mrh;        /* milli-%RH */
    bool     sht40_valid;
    uint16_t battery_mv;
    int8_t   rssi_dbm;
    uint32_t now_sec;
} ag_sensor_sample_t;

typedef struct {
    ag_state_t       state;
    ag_leak_source_t leak_source;
    bool             freeze_active;
    bool             low_battery;
    bool             buzzer_on;
    bool             wifi_tx_required;
    bool             remote_muted;
    uint32_t         muted_until_sec;
    uint32_t         next_sleep_sec;
    uint8_t          battery_pct;
    const char      *event_type;
} ag_fsm_output_t;

typedef struct {
    ag_config_t config;
    ag_state_t  state;
    bool        freeze_latched;
    uint32_t    muted_until_sec;
    uint32_t    alarm_seq;
} ag_fsm_t;

#ifdef __cplusplus
}
#endif

#endif /* AQUAGUARD_TYPES_H */
