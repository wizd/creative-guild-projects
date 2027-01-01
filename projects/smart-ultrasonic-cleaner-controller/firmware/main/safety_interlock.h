#ifndef CLEANTIMER_SAFETY_INTERLOCK_H
#define CLEANTIMER_SAFETY_INTERLOCK_H

#include "cleantimer_types.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    ct_fault_t latched_fault;
    uint32_t dry_run_accum_ms;
    float last_valid_temp_c;
} ct_safety_t;

void ct_safety_init(ct_safety_t *safety);

/* Evaluates sensors and updates latched_fault. Returns current latched fault. */
ct_fault_t ct_safety_evaluate(ct_safety_t *safety, const ct_sensor_input_t *input, uint32_t dt_ms);

/* Attempts to clear a latched fault after explicit user acknowledgement.
 * Succeeds ONLY when physical hazard is resolved (liquid present, sensor OK, temp < 55C). */
bool ct_safety_try_reset(ct_safety_t *safety, const ct_sensor_input_t *input);

const char *ct_fault_to_string(ct_fault_t fault);

#ifdef __cplusplus
}
#endif

#endif /* CLEANTIMER_SAFETY_INTERLOCK_H */
