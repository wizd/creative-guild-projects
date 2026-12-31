#ifndef FEEDER_TYPES_H
#define FEEDER_TYPES_H

#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <time.h>

#ifdef __cplusplus
extern "C" {
#endif

#define FEEDER_FW_VERSION         "1.0.0"
#define FEEDER_MODEL_NAME         "GuildFeeder-500ml-#26"

#define FEEDER_MAX_SCHEDULES      12
#define FEEDER_MAX_LOGS           100
#define FEEDER_MAX_PORTIONS       10
#define FEEDER_MIN_PORTIONS       1

#define FEEDER_LABEL_LEN          28
#define FEEDER_SSID_LEN           33
#define FEEDER_PASS_LEN           65
#define FEEDER_TZ_LEN             48
#define FEEDER_TOKEN_LEN          48

/* Safe servo mechanical bounds matching Project #26 enclosure (0..80 deg nominal, max 120 deg) */
#define FEEDER_SERVO_MIN_DEG      0
#define FEEDER_SERVO_MAX_DEG      120
#define FEEDER_SERVO_MIN_US       500
#define FEEDER_SERVO_MAX_US       2500
#define FEEDER_MAX_OPEN_MS        5000

/* Weekday bitmask: bit0 = Sun, bit1 = Mon, ..., bit6 = Sat */
#define FEEDER_DAY_SUN            (1U << 0)
#define FEEDER_DAY_MON            (1U << 1)
#define FEEDER_DAY_TUE            (1U << 2)
#define FEEDER_DAY_WED            (1U << 3)
#define FEEDER_DAY_THU            (1U << 4)
#define FEEDER_DAY_FRI            (1U << 5)
#define FEEDER_DAY_SAT            (1U << 6)
#define FEEDER_DAY_ALL            0x7FU

typedef enum {
    FEED_SRC_UNKNOWN  = 0,
    FEED_SRC_SCHEDULE = 1,
    FEED_SRC_BUTTON   = 2,
    FEED_SRC_WEB      = 3,
    FEED_SRC_APP      = 4
} feed_source_t;

typedef enum {
    FEED_RES_OK            = 0,
    FEED_RES_LOW_FOOD_WARN = 1,
    FEED_RES_BUSY          = 2,
    FEED_RES_ERROR         = 3
} feed_result_t;

typedef enum {
    IR_MODE_DIGITAL = 0, /* Use GPIO35 digital comparator output */
    IR_MODE_ANALOG  = 1  /* Use GPIO34 ADC1_CH6 millivolt threshold + hysteresis */
} ir_mode_t;

typedef enum {
    WIFI_STATE_IDLE = 0,
    WIFI_STATE_AP_PORTAL = 1,
    WIFI_STATE_STA_CONNECTING = 2,
    WIFI_STATE_STA_CONNECTED = 3
} wifi_state_t;

typedef struct {
    uint16_t closed_deg;           /* Default 0 deg */
    uint16_t open_deg;             /* Default 80 deg */
    uint16_t portion_ms;           /* Gate hold time per portion (default 650 ms) */
    uint16_t grams_per_portion;    /* Estimated dry kibble grams per portion (default 10 g) */
    uint8_t  default_portions;     /* Physical button default portion count (default 1) */
    bool     anti_jam_enabled;     /* Micro-wiggle during open to prevent kibble bridging */
    bool     buzzer_enabled;       /* Short chime on dispense if buzzer populated */

    ir_mode_t ir_mode;             /* Digital or Analog ADC1 */
    bool     ir_low_active_high;   /* Digital: true if HIGH means low food (no IR reflection) */
    uint16_t ir_adc_threshold_mv;  /* Analog: mV threshold for low food (default 1650 mV) */
    uint16_t ir_adc_hysteresis_mv; /* Analog: hysteresis band (default 150 mV) */

    char     timezone[FEEDER_TZ_LEN];       /* POSIX TZ string, default "CST-8" */
    char     api_token[FEEDER_TOKEN_LEN];   /* Optional X-API-Token for write endpoints */
} feeder_settings_t;

typedef struct {
    char ssid[FEEDER_SSID_LEN];
    char password[FEEDER_PASS_LEN];
    bool configured;
} wifi_creds_t;

typedef struct {
    uint8_t id;                      /* 1..FEEDER_MAX_SCHEDULES (0 = empty slot) */
    bool    enabled;
    uint8_t hour;                    /* 0..23 */
    uint8_t minute;                  /* 0..59 */
    uint8_t days_mask;               /* Bitmask bit0=Sun..bit6=Sat */
    uint8_t portions;                /* 1..FEEDER_MAX_PORTIONS */
    char    label[FEEDER_LABEL_LEN]; /* UTF-8 label */
} feed_schedule_t;

typedef struct {
    uint32_t      seq;          /* Monotonic sequence number */
    int64_t       timestamp;    /* Unix epoch seconds (0 if NTP not synced) */
    feed_source_t source;
    uint8_t       schedule_id;  /* 0 if manual */
    uint8_t       portions;
    uint16_t      grams_est;
    uint16_t      open_ms;
    bool          food_low;     /* IR state sampled at dispense time */
    feed_result_t result;
} feed_log_entry_t;

typedef struct {
    uint32_t today_feeds;
    uint32_t today_portions;
    uint32_t today_grams;
    uint32_t total_feeds;
    uint32_t daily_grams_7d[7]; /* [0]=6 days ago .. [6]=today */
} feed_stats_t;

typedef struct {
    bool         low_food;
    bool         raw_digital;
    uint16_t     adc_mv;
    ir_mode_t    mode;
    uint8_t      debounce_count;
} ir_status_t;

typedef struct {
    bool     busy;
    uint16_t current_deg;
    bool     pwm_attached;
    uint32_t total_cycles;
} servo_status_t;

typedef struct {
    wifi_state_t state;
    char         ssid[FEEDER_SSID_LEN];
    char         ap_ssid[FEEDER_SSID_LEN];
    char         ip[20];
    int8_t       rssi;
    bool         ntp_synced;
    int64_t      unix_time;
    char         iso_time[32];
} net_status_t;

typedef struct {
    bool    has_next;
    uint8_t schedule_id;
    uint8_t hour;
    uint8_t minute;
    uint8_t portions;
    int32_t minutes_until;
    char    label[FEEDER_LABEL_LEN];
} next_schedule_info_t;

void feeder_settings_default(feeder_settings_t *cfg);
const char *feed_source_to_str(feed_source_t src);
feed_source_t feed_source_from_str(const char *str);
const char *feed_result_to_str(feed_result_t res);
const char *wifi_state_to_str(wifi_state_t st);

#ifdef __cplusplus
}
#endif

#endif /* FEEDER_TYPES_H */
