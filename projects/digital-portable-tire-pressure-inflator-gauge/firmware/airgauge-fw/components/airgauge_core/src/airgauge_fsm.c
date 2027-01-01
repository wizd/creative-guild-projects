#include "airgauge_fsm.h"
#include <string.h>

void airgauge_fsm_default_config(airgauge_fsm_config_t *cfg) {
    if (!cfg) return;
    cfg->hysteresis_kpa = AIRGAUGE_DEFAULT_HYSTERESIS_KPA;
    cfg->hose_backpressure_kpa = AIRGAUGE_DEFAULT_HOSE_DROP_KPA;
    cfg->max_run_ms = AIRGAUGE_DEFAULT_MAX_RUN_MS;
    cfg->cooldown_ms = AIRGAUGE_DEFAULT_COOLDOWN_MS;
    cfg->settle_ms = AIRGAUGE_DEFAULT_SETTLE_MS;
    cfg->uvlo_cutoff_v = AIRGAUGE_DEFAULT_UVLO_CUTOFF_V;
    cfg->uvlo_warn_v = AIRGAUGE_DEFAULT_UVLO_WARN_V;
    cfg->uvlo_recover_v = AIRGAUGE_DEFAULT_UVLO_RECOVER_V;
    cfg->overpressure_kpa = AIRGAUGE_DEFAULT_OVERPRESSURE_KPA;
    cfg->max_settle_retries = 3;
}

void airgauge_fsm_init(airgauge_fsm_t *fsm, const airgauge_fsm_config_t *cfg) {
    if (!fsm) return;
    memset(fsm, 0, sizeof(*fsm));
    if (cfg) {
        fsm->cfg = *cfg;
    } else {
        airgauge_fsm_default_config(&fsm->cfg);
    }
    airgauge_cal_init_default(&fsm->cal);
    airgauge_filter_init(&fsm->filter, 0.30, 0.10);
    fsm->state = AIRGAUGE_STATE_IDLE;
    fsm->battery_v = 11.4;
}

static void kill_outputs(airgauge_fsm_t *fsm) {
    fsm->pump_on = false;
    fsm->bleed_on = false;
}

bool airgauge_fsm_start(airgauge_fsm_t *fsm, double target_kpa) {
    if (!fsm) return false;
    if (target_kpa <= 0.0 || target_kpa > fsm->cfg.overpressure_kpa) {
        return false;
    }
    if (fsm->cooldown_remaining_ms > 0) {
        return false; /* Mandatory overheat cooldown active */
    }
    if (fsm->state == AIRGAUGE_STATE_FAULT_TIMEOUT ||
        fsm->state == AIRGAUGE_STATE_FAULT_UNDERVOLTAGE ||
        fsm->state == AIRGAUGE_STATE_FAULT_OVERPRESSURE ||
        fsm->state == AIRGAUGE_STATE_FAULT_SENSOR) {
        return false;
    }
    if (fsm->battery_v < fsm->cfg.uvlo_cutoff_v) {
        kill_outputs(fsm);
        fsm->state = AIRGAUGE_STATE_FAULT_UNDERVOLTAGE;
        return false;
    }
    fsm->target_kpa = target_kpa;
    fsm->pump_run_ms = 0;
    fsm->settle_elapsed_ms = 0;
    fsm->settle_retries = 0;

    /* Respect hysteresis: if already within [target - hysteresis, +inf), mark reached without motor chatter */
    if (fsm->filter.initialized && fsm->filtered_kpa >= (target_kpa - fsm->cfg.hysteresis_kpa)) {
        kill_outputs(fsm);
        fsm->settled_kpa = fsm->filtered_kpa;
        fsm->state = AIRGAUGE_STATE_TARGET_REACHED;
        return true;
    }

    fsm->state = AIRGAUGE_STATE_INFLATING;
    fsm->pump_on = true;
    fsm->bleed_on = false;
    return true;
}

void airgauge_fsm_stop(airgauge_fsm_t *fsm) {
    if (!fsm) return;
    kill_outputs(fsm);
    if (fsm->state == AIRGAUGE_STATE_INFLATING ||
        fsm->state == AIRGAUGE_STATE_SETTLING ||
        fsm->state == AIRGAUGE_STATE_TARGET_REACHED) {
        fsm->state = AIRGAUGE_STATE_IDLE;
    }
}

bool airgauge_fsm_clear_fault(airgauge_fsm_t *fsm) {
    if (!fsm) return false;
    if (fsm->state == AIRGAUGE_STATE_FAULT_TIMEOUT && fsm->cooldown_remaining_ms > 0) {
        return false;
    }
    if (fsm->state == AIRGAUGE_STATE_FAULT_UNDERVOLTAGE && fsm->battery_v < fsm->cfg.uvlo_recover_v) {
        return false;
    }
    kill_outputs(fsm);
    fsm->state = AIRGAUGE_STATE_IDLE;
    return true;
}

void airgauge_fsm_tick(airgauge_fsm_t *fsm,
                       uint32_t dt_ms,
                       double raw_kpa,
                       bool sensor_ok,
                       double battery_v) {
    if (!fsm) return;

    fsm->battery_v = battery_v;
    fsm->low_battery_warn = (battery_v < fsm->cfg.uvlo_warn_v);

    /* Advance thermal cooldown timer whenever pump is off */
    if (!fsm->pump_on && fsm->cooldown_remaining_ms > 0) {
        if (dt_ms >= fsm->cooldown_remaining_ms) {
            fsm->cooldown_remaining_ms = 0;
        } else {
            fsm->cooldown_remaining_ms -= dt_ms;
        }
    }

    /* Safety priority 1: Sensor integrity fault */
    if (!sensor_ok) {
        kill_outputs(fsm);
        fsm->state = AIRGAUGE_STATE_FAULT_SENSOR;
        return;
    }

    double cal_kpa = airgauge_cal_apply(&fsm->cal, raw_kpa);
    fsm->filtered_kpa = airgauge_filter_update(&fsm->filter, cal_kpa, fsm->pump_on);

    /* Safety priority 2: Overpressure hard ceiling */
    if (fsm->filtered_kpa >= fsm->cfg.overpressure_kpa) {
        kill_outputs(fsm);
        fsm->state = AIRGAUGE_STATE_FAULT_OVERPRESSURE;
        return;
    }

    /* Safety priority 3: 3S Li-ion undervoltage protection during active inflation */
    if ((fsm->state == AIRGAUGE_STATE_INFLATING || fsm->state == AIRGAUGE_STATE_SETTLING) &&
        battery_v < fsm->cfg.uvlo_cutoff_v) {
        kill_outputs(fsm);
        fsm->state = AIRGAUGE_STATE_FAULT_UNDERVOLTAGE;
        return;
    }

    switch (fsm->state) {
        case AIRGAUGE_STATE_INFLATING:
            fsm->pump_on = true;
            fsm->pump_run_ms += dt_ms;

            /* Safety priority 4: 10-minute (600,000 ms) overheat timeout */
            if (fsm->pump_run_ms >= fsm->cfg.max_run_ms) {
                kill_outputs(fsm);
                fsm->cooldown_remaining_ms = fsm->cfg.cooldown_ms;
                fsm->state = AIRGAUGE_STATE_FAULT_TIMEOUT;
                return;
            }

            /* Dynamic hose backpressure compensation trigger -> pause for static settle check */
            if (fsm->filtered_kpa >= (fsm->target_kpa + fsm->cfg.hose_backpressure_kpa)) {
                fsm->pump_on = false;
                fsm->settle_elapsed_ms = 0;
                fsm->state = AIRGAUGE_STATE_SETTLING;
            }
            break;

        case AIRGAUGE_STATE_SETTLING:
            fsm->pump_on = false;
            fsm->settle_elapsed_ms += dt_ms;
            if (fsm->settle_elapsed_ms >= fsm->cfg.settle_ms) {
                fsm->settled_kpa = fsm->filtered_kpa;
                /* Accept if settled pressure >= target - 0.15 PSI (1.03 kPa) or retry budget exhausted */
                if (fsm->settled_kpa >= (fsm->target_kpa - 1.034) ||
                    fsm->settle_retries >= fsm->cfg.max_settle_retries) {
                    kill_outputs(fsm);
                    fsm->state = AIRGAUGE_STATE_TARGET_REACHED;
                } else {
                    fsm->settle_retries++;
                    fsm->pump_on = true;
                    fsm->state = AIRGAUGE_STATE_INFLATING;
                }
            }
            break;

        case AIRGAUGE_STATE_TARGET_REACHED:
        case AIRGAUGE_STATE_IDLE:
        case AIRGAUGE_STATE_FAULT_TIMEOUT:
        case AIRGAUGE_STATE_FAULT_UNDERVOLTAGE:
        case AIRGAUGE_STATE_FAULT_OVERPRESSURE:
        case AIRGAUGE_STATE_FAULT_SENSOR:
        default:
            kill_outputs(fsm);
            break;
    }
}

const char *airgauge_state_name(airgauge_state_t state) {
    switch (state) {
        case AIRGAUGE_STATE_IDLE:               return "IDLE";
        case AIRGAUGE_STATE_INFLATING:          return "INFLATING";
        case AIRGAUGE_STATE_SETTLING:           return "SETTLING";
        case AIRGAUGE_STATE_TARGET_REACHED:     return "TARGET_REACHED";
        case AIRGAUGE_STATE_FAULT_TIMEOUT:      return "FAULT_TIMEOUT";
        case AIRGAUGE_STATE_FAULT_UNDERVOLTAGE: return "FAULT_UNDERVOLTAGE";
        case AIRGAUGE_STATE_FAULT_OVERPRESSURE: return "FAULT_OVERPRESSURE";
        case AIRGAUGE_STATE_FAULT_SENSOR:       return "FAULT_SENSOR";
        default:                                return "UNKNOWN";
    }
}
