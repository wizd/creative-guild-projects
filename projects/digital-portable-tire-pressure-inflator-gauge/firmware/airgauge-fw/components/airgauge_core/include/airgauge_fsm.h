#ifndef AIRGAUGE_FSM_H
#define AIRGAUGE_FSM_H

#include "airgauge_filter.h"
#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define AIRGAUGE_DEFAULT_HYSTERESIS_KPA     3.4473786 /* 0.50 PSI */
#define AIRGAUGE_DEFAULT_HOSE_DROP_KPA      4.1368544 /* 0.60 PSI dynamic backpressure */
#define AIRGAUGE_DEFAULT_MAX_RUN_MS         600000U   /* 10 minutes overheat timeout */
#define AIRGAUGE_DEFAULT_COOLDOWN_MS        120000U   /* 2 minutes cooldown lockout */
#define AIRGAUGE_DEFAULT_SETTLE_MS          300U      /* 300ms static pressure settle check */
#define AIRGAUGE_DEFAULT_UVLO_CUTOFF_V      9.6       /* 3.2V/cell 3S hard shutoff */
#define AIRGAUGE_DEFAULT_UVLO_WARN_V        9.9       /* 3.3V/cell 3S warning */
#define AIRGAUGE_DEFAULT_UVLO_RECOVER_V     10.5      /* 3.5V/cell recovery hysteresis */
#define AIRGAUGE_DEFAULT_OVERPRESSURE_KPA   930.7922  /* 135 PSI safety cap */

typedef enum {
    AIRGAUGE_STATE_IDLE = 0,
    AIRGAUGE_STATE_INFLATING = 1,
    AIRGAUGE_STATE_SETTLING = 2,
    AIRGAUGE_STATE_TARGET_REACHED = 3,
    AIRGAUGE_STATE_FAULT_TIMEOUT = 4,
    AIRGAUGE_STATE_FAULT_UNDERVOLTAGE = 5,
    AIRGAUGE_STATE_FAULT_OVERPRESSURE = 6,
    AIRGAUGE_STATE_FAULT_SENSOR = 7
} airgauge_state_t;

typedef struct {
    double hysteresis_kpa;
    double hose_backpressure_kpa;
    uint32_t max_run_ms;
    uint32_t cooldown_ms;
    uint32_t settle_ms;
    double uvlo_cutoff_v;
    double uvlo_warn_v;
    double uvlo_recover_v;
    double overpressure_kpa;
    uint8_t max_settle_retries;
} airgauge_fsm_config_t;

typedef struct {
    airgauge_fsm_config_t cfg;
    airgauge_state_t state;
    airgauge_filter_t filter;
    airgauge_cal_t cal;
    double target_kpa;
    double filtered_kpa;
    double settled_kpa;
    double battery_v;
    bool pump_on;
    bool bleed_on;
    bool low_battery_warn;
    uint32_t pump_run_ms;
    uint32_t settle_elapsed_ms;
    uint32_t cooldown_remaining_ms;
    uint8_t settle_retries;
} airgauge_fsm_t;

void airgauge_fsm_default_config(airgauge_fsm_config_t *cfg);
void airgauge_fsm_init(airgauge_fsm_t *fsm, const airgauge_fsm_config_t *cfg);
bool airgauge_fsm_start(airgauge_fsm_t *fsm, double target_kpa);
void airgauge_fsm_stop(airgauge_fsm_t *fsm);
bool airgauge_fsm_clear_fault(airgauge_fsm_t *fsm);

/* Step the state machine by dt_ms using raw sensor kPa (with sensor_ok flag) and 3S battery voltage */
void airgauge_fsm_tick(airgauge_fsm_t *fsm,
                       uint32_t dt_ms,
                       double raw_kpa,
                       bool sensor_ok,
                       double battery_v);

const char *airgauge_state_name(airgauge_state_t state);

#ifdef __cplusplus
}
#endif

#endif /* AIRGAUGE_FSM_H */
