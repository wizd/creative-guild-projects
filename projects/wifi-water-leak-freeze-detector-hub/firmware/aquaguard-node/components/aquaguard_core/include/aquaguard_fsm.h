#ifndef AQUAGUARD_FSM_H
#define AQUAGUARD_FSM_H

#include "aquaguard_types.h"

#ifdef __cplusplus
extern "C" {
#endif

void ag_fsm_init(ag_fsm_t *fsm, const ag_config_t *cfg);
void ag_fsm_apply_server_sync(ag_fsm_t *fsm, uint32_t now_sec, bool remote_mute_active, int32_t freeze_threshold_mc);
ag_fsm_output_t ag_fsm_step(ag_fsm_t *fsm, const ag_sensor_sample_t *sample);
const char *ag_leak_source_str(ag_leak_source_t src);
const char *ag_wake_reason_str(ag_wake_reason_t reason);

#ifdef __cplusplus
}
#endif

#endif /* AQUAGUARD_FSM_H */
