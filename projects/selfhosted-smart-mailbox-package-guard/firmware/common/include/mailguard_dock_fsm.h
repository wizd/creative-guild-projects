#ifndef MAILGUARD_DOCK_FSM_H
#define MAILGUARD_DOCK_FSM_H

#include "mailguard_protocol.h"
#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Matches Phase 1 MECHANICAL_INTERFACE.json indoor.flag angles */
#define MG_FLAG_ANGLE_RAISED_DEG   0
#define MG_FLAG_ANGLE_LOWERED_DEG -90
#define MG_SERVO_POWER_SETTLE_MS   900u
#define MG_BTN_DEBOUNCE_MS         40u
#define MG_BTN_LONG_PRESS_MS       3000u
#define MG_GREEN_CONFIRM_MS        1800u

typedef enum {
    MG_DOCK_ACT_NONE = 0,
    MG_DOCK_ACT_ACK_RESET = 1,
    MG_DOCK_ACT_SELF_TEST = 2,
} mg_dock_action_t;

typedef struct {
    bool flag_raised;
    uint16_t parcel_count;
    bool low_battery_warn;
    int16_t target_angle_deg;
    int16_t current_angle_deg;
    bool servo_power_on;
    uint32_t servo_active_ms;
    uint8_t led_ww_duty;
    uint8_t led_grn_duty;
    uint32_t green_confirm_ms;
    uint32_t phase_ms;
    bool btn_prev_raw;
    uint32_t btn_hold_ms;
    bool btn_long_fired;
} mg_dock_state_t;

void mg_dock_init(mg_dock_state_t *st);
void mg_dock_on_event(mg_dock_state_t *st, const mg_telemetry_t *evt);
void mg_dock_remote_reset(mg_dock_state_t *st);
mg_dock_action_t mg_dock_tick(mg_dock_state_t *st, uint32_t dt_ms, bool btn_raw_pressed);
uint16_t mg_dock_angle_to_pwm_us(int16_t angle_deg);

#ifdef __cplusplus
}
#endif

#endif /* MAILGUARD_DOCK_FSM_H */
