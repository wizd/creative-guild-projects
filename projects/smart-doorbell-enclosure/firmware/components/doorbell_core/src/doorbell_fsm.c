#include "doorbell_fsm.h"

#include <string.h>

void doorbell_fsm_default_cfg(doorbell_fsm_cfg_t *cfg)
{
    if (!cfg) {
        return;
    }
    cfg->debounce_ms      = 30U;
    cfg->long_press_ms    = 5000U;
    cfg->ring_cooldown_ms = 2500U;
    cfg->pir_cooldown_ms  = 15000U;
    cfg->pir_enabled      = true;
}

void doorbell_fsm_init(doorbell_fsm_t *fsm, const doorbell_fsm_cfg_t *cfg)
{
    if (!fsm) {
        return;
    }
    memset(fsm, 0, sizeof(*fsm));
    if (cfg) {
        fsm->cfg = *cfg;
    } else {
        doorbell_fsm_default_cfg(&fsm->cfg);
    }
}

void doorbell_fsm_update_cfg(doorbell_fsm_t *fsm, const doorbell_fsm_cfg_t *cfg)
{
    if (!fsm || !cfg) {
        return;
    }
    fsm->cfg = *cfg;
}

doorbell_fsm_events_t doorbell_fsm_tick(doorbell_fsm_t *fsm,
                                        uint64_t now_ms,
                                        bool btn_pressed,
                                        bool pir_active)
{
    doorbell_fsm_events_t ev = { false, false, false };
    if (!fsm) {
        return ev;
    }

    /* 1. Button debounce */
    if (btn_pressed != fsm->btn_raw_last) {
        fsm->btn_raw_last  = btn_pressed;
        fsm->btn_change_ms = now_ms;
    } else if (btn_pressed != fsm->btn_stable &&
               (now_ms - fsm->btn_change_ms) >= fsm->cfg.debounce_ms) {
        fsm->btn_stable = btn_pressed;
        if (fsm->btn_stable) {
            /* Stable press edge */
            fsm->btn_pressed_since_ms = now_ms;
            fsm->btn_long_fired       = false;
        } else {
            /* Stable release edge: if long-press did not fire, emit ring press */
            if (!fsm->btn_long_fired) {
                if (!fsm->has_rung_once ||
                    (now_ms - fsm->last_ring_ms) >= fsm->cfg.ring_cooldown_ms) {
                    ev.ring_triggered  = true;
                    fsm->last_ring_ms  = now_ms;
                    fsm->has_rung_once = true;
                }
            }
        }
    }

    /* 2. Long-press detection while held */
    if (fsm->btn_stable && !fsm->btn_long_fired &&
        (now_ms - fsm->btn_pressed_since_ms) >= fsm->cfg.long_press_ms) {
        fsm->btn_long_fired    = true;
        ev.wifi_prov_triggered = true;
    }

    /* 3. PIR rising-edge + cooldown */
    if (fsm->cfg.pir_enabled) {
        if (pir_active && !fsm->pir_last) {
            if (!fsm->has_pir_once ||
                (now_ms - fsm->last_pir_ms) >= fsm->cfg.pir_cooldown_ms) {
                ev.pir_triggered  = true;
                fsm->last_pir_ms  = now_ms;
                fsm->has_pir_once = true;
            }
        }
    }
    fsm->pir_last = pir_active;

    return ev;
}
