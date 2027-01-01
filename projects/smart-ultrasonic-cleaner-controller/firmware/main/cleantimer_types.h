#ifndef CLEANTIMER_TYPES_H
#define CLEANTIMER_TYPES_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Hardware GPIO Mapping (matches KiCad 8/9 cleantimer-ultra.kicad_sch) */
#define CT_GPIO_NTC_ADC        0
#define CT_GPIO_TEMP_DQ        1
#define CT_GPIO_FLOAT_SW       2
#define CT_GPIO_BUZZER_DRV     3
#define CT_GPIO_SSR_US_CTRL    4
#define CT_GPIO_SSR_HEAT_CTRL  5
#define CT_GPIO_I2C_SDA        6
#define CT_GPIO_I2C_SCL        7
#define CT_GPIO_ENC_A          8
#define CT_GPIO_ENC_BTN        9
#define CT_GPIO_ENC_B          10

/* Safety Interlock Hard Constants */
#define CT_TEMP_HARD_LIMIT_C     60.0f
#define CT_TEMP_RECOVER_LIMIT_C  55.0f
#define CT_TEMP_MAX_SETPOINT_C   58.0f
#define CT_TEMP_SENSOR_MIN_C    -10.0f
#define CT_TEMP_SENSOR_MAX_C    105.0f
#define CT_DRY_RUN_DEBOUNCE_MS   300u

#define CT_RECIPE_COUNT_BUILTIN  5u
#define CT_MIN_DURATION_S        30u
#define CT_MAX_DURATION_S        1800u

typedef enum {
    CT_STATE_IDLE = 0,
    CT_STATE_RUNNING,
    CT_STATE_PAUSED,
    CT_STATE_COMPLETE,
    CT_STATE_FAULT_LOCKOUT
} ct_state_t;

typedef enum {
    CT_FAULT_NONE = 0,
    CT_FAULT_DRY_RUN,
    CT_FAULT_OVER_TEMP,
    CT_FAULT_SENSOR_ERROR
} ct_fault_t;

typedef enum {
    CT_DEGAS_NONE = 0,
    CT_DEGAS_PULSE,
    CT_DEGAS_TWO_STAGE
} ct_degas_mode_t;

typedef enum {
    CT_BUZZER_OFF = 0,
    CT_BUZZER_CLICK,
    CT_BUZZER_START,
    CT_BUZZER_COMPLETE,
    CT_BUZZER_ALARM
} ct_buzzer_pattern_t;

typedef enum {
    CT_EVT_NONE = 0,
    CT_EVT_NEXT_RECIPE,
    CT_EVT_PREV_RECIPE,
    CT_EVT_START_PAUSE,
    CT_EVT_STOP_OR_ACK
} ct_event_t;

typedef struct {
    uint8_t id;
    char slug[24];
    char name[32];
    uint32_t duration_s;
    ct_degas_mode_t degas_mode;
    uint16_t degas_on_ms;
    uint16_t degas_off_ms;
    uint32_t stage1_duration_s;   /* Used for CT_DEGAS_TWO_STAGE */
    uint16_t stage2_on_ms;
    uint16_t stage2_off_ms;
    bool heater_enabled;
    float target_temp_c;
    float max_allowed_temp_c;
} ct_recipe_t;

typedef struct {
    float tank_temp_c;
    bool sensor_ok;
    bool liquid_present;          /* true = float switch closed (safe liquid level) */
} ct_sensor_input_t;

typedef struct {
    bool ssr_ultrasonic_on;       /* Drives optocoupler U3 -> isolated US SSR loop */
    bool ssr_heater_on;           /* Drives optocoupler U4 -> isolated Heater SSR loop */
    bool led_ultrasonic_on;
    bool led_heater_on;
    float heater_duty_pct;        /* 0.0 .. 100.0 PID output */
    ct_buzzer_pattern_t buzzer;
} ct_outputs_t;

#ifdef __cplusplus
}
#endif

#endif /* CLEANTIMER_TYPES_H */
