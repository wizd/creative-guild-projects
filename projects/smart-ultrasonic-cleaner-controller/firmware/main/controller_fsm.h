#ifndef CLEANTIMER_CONTROLLER_FSM_H
#define CLEANTIMER_CONTROLLER_FSM_H

#include "cleantimer_types.h"
#include "pid_heater.h"
#include "safety_interlock.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    ct_state_t state;
    uint8_t selected_recipe_idx;
    ct_recipe_t active_recipe;
    bool using_custom_recipe;

    uint32_t elapsed_ms;
    uint32_t remaining_ms;
    uint32_t degas_cycle_ms;
    bool degas_pulse_high;

    ct_safety_t safety;
    ct_pid_heater_t pid;
    ct_outputs_t outputs;
    ct_sensor_input_t last_sensor;
} ct_controller_t;

void ct_controller_init(ct_controller_t *ctrl);
bool ct_controller_select_builtin(ct_controller_t *ctrl, uint8_t index);
bool ct_controller_load_custom_recipe(ct_controller_t *ctrl, const ct_recipe_t *recipe);
void ct_controller_handle_event(ct_controller_t *ctrl, ct_event_t evt, const ct_sensor_input_t *sensor);
ct_outputs_t ct_controller_tick(ct_controller_t *ctrl, const ct_sensor_input_t *sensor, uint32_t dt_ms);
const char *ct_state_to_string(ct_state_t state);

#ifdef __cplusplus
}
#endif

#endif /* CLEANTIMER_CONTROLLER_FSM_H */
