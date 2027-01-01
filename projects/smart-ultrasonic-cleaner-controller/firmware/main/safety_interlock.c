#include "safety_interlock.h"
#include <math.h>
#include <stddef.h>

static bool is_sensor_reading_sane(const ct_sensor_input_t *input) {
    if (input == NULL || !input->sensor_ok || !isfinite(input->tank_temp_c)) {
        return false;
    }
    if (input->tank_temp_c < CT_TEMP_SENSOR_MIN_C || input->tank_temp_c > CT_TEMP_SENSOR_MAX_C) {
        return false;
    }
    return true;
}

void ct_safety_init(ct_safety_t *safety) {
    if (safety == NULL) return;
    safety->latched_fault = CT_FAULT_NONE;
    safety->dry_run_accum_ms = 0u;
    safety->last_valid_temp_c = 25.0f;
}

ct_fault_t ct_safety_evaluate(ct_safety_t *safety, const ct_sensor_input_t *input, uint32_t dt_ms) {
    if (safety == NULL || input == NULL) {
        return CT_FAULT_SENSOR_ERROR;
    }

    /* Priority 1: Sensor integrity */
    if (!is_sensor_reading_sane(input)) {
        safety->latched_fault = CT_FAULT_SENSOR_ERROR;
        return safety->latched_fault;
    }
    safety->last_valid_temp_c = input->tank_temp_c;

    /* Priority 2: Hard Over-Temperature Cutoff (>= 60.0 C) — immediate zero-delay trip */
    if (input->tank_temp_c >= CT_TEMP_HARD_LIMIT_C) {
        safety->latched_fault = CT_FAULT_OVER_TEMP;
        return safety->latched_fault;
    }

    /* Priority 3: Dry-run / Low-Liquid float switch interlock with 300ms splash debounce */
    if (!input->liquid_present) {
        if (safety->dry_run_accum_ms < CT_DRY_RUN_DEBOUNCE_MS) {
            safety->dry_run_accum_ms += dt_ms;
        }
        if (safety->dry_run_accum_ms >= CT_DRY_RUN_DEBOUNCE_MS) {
            safety->latched_fault = CT_FAULT_DRY_RUN;
        }
    } else {
        safety->dry_run_accum_ms = 0u;
    }

    return safety->latched_fault;
}

bool ct_safety_try_reset(ct_safety_t *safety, const ct_sensor_input_t *input) {
    if (safety == NULL || input == NULL) {
        return false;
    }
    if (!is_sensor_reading_sane(input)) {
        return false;
    }
    if (!input->liquid_present) {
        return false;
    }
    if (input->tank_temp_c >= CT_TEMP_RECOVER_LIMIT_C) {
        return false;
    }
    safety->latched_fault = CT_FAULT_NONE;
    safety->dry_run_accum_ms = 0u;
    return true;
}

const char *ct_fault_to_string(ct_fault_t fault) {
    switch (fault) {
        case CT_FAULT_NONE:         return "NONE";
        case CT_FAULT_DRY_RUN:      return "DRY_RUN_FLOAT";
        case CT_FAULT_OVER_TEMP:    return "OVER_TEMP_60C";
        case CT_FAULT_SENSOR_ERROR: return "SENSOR_FAULT";
        default:                    return "UNKNOWN";
    }
}
