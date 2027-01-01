#ifndef FMLINK_CORE_H
#define FMLINK_CORE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* ---- FM Band & Micro-Power Compliance Bounds ---- */
#define FMLINK_FREQ_MIN_KHZ      87500U
#define FMLINK_FREQ_MAX_KHZ      108000U
#define FMLINK_FREQ_STEP_KHZ     100U
#define FMLINK_PRESET_COUNT      3U

/* QN8027 compliant PA ceiling (paired with 20dB hardware Pi-attenuator -> <=10nW ERP) */
#define QN8027_PAC_MAX_SAFE      0x28U
#define KT0803L_RFGAIN_MAX_SAFE  0x03U

/* ---- QN8027 & KT0803L Register Representations ---- */
typedef struct {
    uint32_t freq_khz;
    uint16_t ch;            /* 10-bit channel code: (freq_khz - 76000) / 50 */
    uint8_t  reg_system_00; /* [7:2] mode/reset/tx, [1:0] CH[9:8] */
    uint8_t  reg_ch1_01;    /* [7:0] CH[7:0] */
    uint8_t  reg_gplt_02;   /* [7] pre-emphasis 75us/50us, [6:0] pilot/gain */
    uint8_t  reg_pac_04;    /* [6:0] PA output power clamped to QN8027_PAC_MAX_SAFE */
    bool     stereo;
    uint8_t  preemphasis_us;
} qn8027_regs_t;

typedef struct {
    uint32_t freq_khz;
    uint16_t chsel;         /* 12-bit channel code: freq_khz / 50 */
    uint8_t  reg_00;        /* CHSEL[8:1] */
    uint8_t  reg_01;        /* [7] CHSEL[0], [5:3] RFGAIN, [2:0] PGA */
    uint8_t  reg_02;        /* [2:0] CHSEL[11:9], [7] pre-emphasis */
    uint8_t  reg_04;        /* [6] mono, [1:0] bass boost (0..3) */
} kt0803l_regs_t;

bool fmlink_freq_is_valid(uint32_t freq_khz);
uint32_t fmlink_freq_clamp_and_snap(uint32_t freq_khz);

bool qn8027_calc_regs(uint32_t freq_khz,
                      uint8_t tx_power_level,
                      bool stereo,
                      uint8_t preemphasis_us,
                      qn8027_regs_t *out);

bool kt0803l_calc_regs(uint32_t freq_khz,
                       uint8_t bass_boost,
                       uint8_t rf_gain,
                       bool stereo,
                       uint8_t preemphasis_us,
                       kt0803l_regs_t *out);

/* ---- RDS Framing (Group 0A PS & Group 2A RT) ---- */
typedef struct {
    bool     enabled;
    bool     mirror_avrcp;
    uint16_t pi_code;
    uint8_t  pty;
    char     ps[9];   /* 8 printable ASCII chars + NUL */
    char     rt[65];  /* 64 printable ASCII chars + NUL */
} fmlink_rds_config_t;

typedef struct {
    uint16_t block_a; /* PI */
    uint16_t block_b; /* Group type + flags + segment index */
    uint16_t block_c; /* AF / RT chars 0..1 */
    uint16_t block_d; /* PS chars 0..1 / RT chars 2..3 */
    uint8_t  bytes[8];
} fmlink_rds_group_t;

void fmlink_rds_sanitize_ps(const char *src, char dst[9]);
void fmlink_rds_sanitize_rt(const char *src, char dst[65]);
bool fmlink_rds_build_group_0a(const fmlink_rds_config_t *cfg, uint8_t seg_idx, fmlink_rds_group_t *out);
bool fmlink_rds_build_group_2a(const fmlink_rds_config_t *cfg, uint8_t seg_idx, fmlink_rds_group_t *out);

/* ---- 12V/24V Automotive Battery Health Monitor ---- */
typedef enum {
    FMLINK_BATT_12V = 12,
    FMLINK_BATT_24V = 24
} fmlink_batt_system_t;

typedef enum {
    BATT_STATE_CRITICAL_LOW = 0,  /* 12V: <11.20V  | 24V: <22.40V */
    BATT_STATE_LOW_ALARM,         /* 12V: <11.80V  | 24V: <23.60V */
    BATT_STATE_NORMAL_STATIC,     /* 12V: 11.80-12.85V | 24V: 23.60-25.70V */
    BATT_STATE_CHARGING_OK,       /* 12V: 12.86-14.80V | 24V: 25.71-29.60V */
    BATT_STATE_OVERVOLT_ALARM     /* 12V: >14.80V  | 24V: >29.60V */
} fmlink_batt_state_t;

typedef struct {
    uint32_t             r_top_ohm;       /* Default 100000 (0.1%) */
    uint32_t             r_bot_ohm;       /* Default 10000  (0.1%) */
    uint32_t             filtered_mv;     /* EMA smoothed battery mV */
    bool                 initialized;
    fmlink_batt_system_t system_voltage;
    fmlink_batt_state_t  state;
    bool                 alarm_active;
} fmlink_batt_monitor_t;

void fmlink_batt_init(fmlink_batt_monitor_t *mon);
uint32_t fmlink_batt_adc_mv_to_vbat_mv(uint32_t adc_mv, uint32_t r_top_ohm, uint32_t r_bot_ohm);
fmlink_batt_state_t fmlink_batt_classify(uint32_t vbat_mv, fmlink_batt_system_t sys_v, bool *alarm_out);
fmlink_batt_state_t fmlink_batt_update(fmlink_batt_monitor_t *mon, uint32_t raw_vbat_mv);
const char *fmlink_batt_state_name(fmlink_batt_state_t state);

/* ---- 3-Slot Blank Frequency Preset Store & Audio Settings ---- */
typedef enum {
    OUTPUT_AUTO_AUX = 0,
    OUTPUT_FM_AND_AUX,
    OUTPUT_FM_ONLY,
    OUTPUT_AUX_ONLY
} fmlink_output_mode_t;

typedef struct {
    uint32_t            presets_khz[FMLINK_PRESET_COUNT];
    uint8_t             active_slot;
    uint32_t            current_freq_khz;
    uint8_t             bass_boost;     /* 0=Off, 1=+3dB, 2=+6dB, 3=+9dB */
    bool                stereo;
    uint8_t             preemphasis_us; /* 50 or 75 */
    fmlink_output_mode_t output_mode;
    uint8_t             volume_pct;     /* 0..100 */
    uint16_t            crc16;
} fmlink_preset_store_t;

uint16_t fmlink_crc16_ccitt(const uint8_t *data, size_t len);
void fmlink_presets_init_defaults(fmlink_preset_store_t *store);
bool fmlink_presets_set_slot(fmlink_preset_store_t *store, uint8_t slot, uint32_t freq_khz);
uint32_t fmlink_presets_cycle_next(fmlink_preset_store_t *store);
void fmlink_presets_seal(fmlink_preset_store_t *store);
bool fmlink_presets_validate(const fmlink_preset_store_t *store);

/* ---- Bluetooth A2DP Auto-Reconnect & Rotary Encoder Gesture FSM ---- */
typedef enum {
    BT_FSM_IDLE = 0,
    BT_FSM_RECONNECTING,
    BT_FSM_CONNECTED,
    BT_FSM_PAIRING_WAIT
} fmlink_bt_state_t;

typedef struct {
    fmlink_bt_state_t state;
    bool              has_last_mac;
    uint8_t           last_mac[6];
    uint8_t           retry_count;
    uint8_t           max_retries;
    uint32_t          next_retry_at_ms;
    bool              reconnect_trigger_pending;
} fmlink_bt_fsm_t;

typedef enum {
    ROTARY_CW = 0,
    ROTARY_CCW,
    ROTARY_CLICK_SINGLE,
    ROTARY_CLICK_DOUBLE,
    ROTARY_CLICK_TRIPLE,
    ROTARY_LONG_PRESS
} fmlink_rotary_event_t;

typedef enum {
    UI_ACTION_NONE = 0,
    UI_ACTION_VOL_UP,
    UI_ACTION_VOL_DOWN,
    UI_ACTION_FREQ_UP,
    UI_ACTION_FREQ_DOWN,
    UI_ACTION_AVRCP_PLAY_PAUSE,
    UI_ACTION_AVRCP_NEXT,
    UI_ACTION_AVRCP_PREV,
    UI_ACTION_CYCLE_PRESET
} fmlink_ui_action_t;

void fmlink_bt_init(fmlink_bt_fsm_t *fsm, const uint8_t last_mac[6], bool has_mac);
void fmlink_bt_on_connect(fmlink_bt_fsm_t *fsm, const uint8_t mac[6]);
void fmlink_bt_on_disconnect(fmlink_bt_fsm_t *fsm, uint32_t now_ms);
bool fmlink_bt_tick(fmlink_bt_fsm_t *fsm, uint32_t now_ms);
fmlink_ui_action_t fmlink_rotary_map_gesture(fmlink_rotary_event_t ev, bool in_tune_mode);

/* ---- Complete Device State & WebSerial Protocol Handler ---- */
typedef struct {
    fmlink_preset_store_t store;
    fmlink_rds_config_t   rds;
    fmlink_batt_monitor_t batt;
    fmlink_bt_fsm_t       bt;
    bool                  aux_plugged;
    char                  avrcp_track[65];
} fmlink_device_state_t;

void fmlink_device_init(fmlink_device_state_t *dev);
bool fmlink_serial_handle_line(fmlink_device_state_t *dev,
                               const char *line,
                               char *resp_buf,
                               size_t resp_size);

#ifdef __cplusplus
}
#endif

#endif /* FMLINK_CORE_H */
