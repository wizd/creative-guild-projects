#ifndef DOORBELL_FSM_H
#define DOORBELL_FSM_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    DB_ACTION_NONE = 0,
    DB_ACTION_RING_PRESS,       /* Short press confirmed on release (or immediate trigger) */
    DB_ACTION_WIFI_PROV_HOLD,   /* Long press held >= long_press_ms (default 5000ms) */
    DB_ACTION_PIR_MOTION,       /* PIR rising edge outside cooldown window */
} doorbell_action_t;

typedef struct {
    uint32_t debounce_ms;       /* Button debounce window (default 30 ms) */
    uint32_t long_press_ms;     /* Long-press threshold for WiFi provisioning (default 5000 ms) */
    uint32_t ring_cooldown_ms;  /* Min interval between consecutive button rings (default 2500 ms) */
    uint32_t pir_cooldown_ms;   /* Min interval between PIR auto-captures (default 15000 ms) */
    bool     pir_enabled;       /* Enable/disable PIR motion trigger */
} doorbell_fsm_cfg_t;

typedef struct {
    doorbell_fsm_cfg_t cfg;
    /* Button state */
    bool     btn_raw_last;
    bool     btn_stable;
    uint64_t btn_change_ms;
    uint64_t btn_pressed_since_ms;
    bool     btn_long_fired;
    uint64_t last_ring_ms;
    bool     has_rung_once;
    /* PIR state */
    bool     pir_last;
    uint64_t last_pir_ms;
    bool     has_pir_once;
} doorbell_fsm_t;

void doorbell_fsm_default_cfg(doorbell_fsm_cfg_t *cfg);
void doorbell_fsm_init(doorbell_fsm_t *fsm, const doorbell_fsm_cfg_t *cfg);
void doorbell_fsm_update_cfg(doorbell_fsm_t *fsm, const doorbell_fsm_cfg_t *cfg);

/**
 * Advance FSM with current millisecond timestamp and raw active-high levels.
 * Note: caller converts active-low physical button to btn_pressed = true when pressed.
 * Returns up to 2 actions bitmask or highest priority action via out flags.
 */
typedef struct {
    bool ring_triggered;
    bool wifi_prov_triggered;
    bool pir_triggered;
} doorbell_fsm_events_t;

doorbell_fsm_events_t doorbell_fsm_tick(doorbell_fsm_t *fsm,
                                        uint64_t now_ms,
                                        bool btn_pressed,
                                        bool pir_active);

#ifdef __cplusplus
}
#endif

#endif /* DOORBELL_FSM_H */
