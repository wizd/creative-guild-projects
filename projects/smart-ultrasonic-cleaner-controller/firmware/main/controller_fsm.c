#include "controller_fsm.h"
#include "recipes.h"
#include <stddef.h>
#include <string.h>

static void zero_outputs(ct_outputs_t *out, ct_buzzer_pattern_t buzzer) {
    out->ssr_ultrasonic_on = false;
    out->ssr_heater_on = false;
    out->led_ultrasonic_on = false;
    out->led_heater_on = false;
    out->heater_duty_pct = 0.0f;
    out->buzzer = buzzer;
}

static bool compute_degas_ultrasonic_gate(ct_controller_t *ctrl, uint32_t dt_ms) {
    const ct_recipe_t *r = &ctrl->active_recipe;
    if (r->degas_mode == CT_DEGAS_NONE) {
        ctrl->degas_pulse_high = true;
        return true;
    }

    uint16_t on_ms = r->degas_on_ms;
    uint16_t off_ms = r->degas_off_ms;
    if (r->degas_mode == CT_DEGAS_TWO_STAGE) {
        uint32_t elapsed_s = ctrl->elapsed_ms / 1000u;
        if (elapsed_s >= r->stage1_duration_s) {
            on_ms = r->stage2_on_ms;
            off_ms = r->stage2_off_ms;
        }
    }

    uint32_t period_ms = (uint32_t)on_ms + (uint32_t)off_ms;
    if (period_ms == 0u) {
        ctrl->degas_pulse_high = true;
        return true;
    }

    uint32_t phase = ctrl->degas_cycle_ms % period_ms;
    bool gate = (phase < (uint32_t)on_ms);
    ctrl->degas_pulse_high = gate;
    ctrl->degas_cycle_ms = (ctrl->degas_cycle_ms + dt_ms) % period_ms;
    return gate;
}

void ct_controller_init(ct_controller_t *ctrl) {
    if (ctrl == NULL) return;
    memset(ctrl, 0, sizeof(*ctrl));
    ctrl->state = CT_STATE_IDLE;
    ct_safety_init(&ctrl->safety);
    ct_pid_init(&ctrl->pid, 12.0f, 0.25f, 4.0f, 10000u);
    ct_controller_select_builtin(ctrl, 0u);
    zero_outputs(&ctrl->outputs, CT_BUZZER_OFF);
}

bool ct_controller_select_builtin(ct_controller_t *ctrl, uint8_t index) {
    if (ctrl == NULL || ctrl->state == CT_STATE_RUNNING || ctrl->state == CT_STATE_FAULT_LOCKOUT) {
        return false;
    }
    const ct_recipe_t *r = ct_recipes_get_builtin(index);
    if (r == NULL) return false;
    ctrl->selected_recipe_idx = index;
    ctrl->active_recipe = *r;
    ctrl->using_custom_recipe = false;
    ctrl->elapsed_ms = 0u;
    ctrl->remaining_ms = r->duration_s * 1000u;
    ctrl->degas_cycle_ms = 0u;
    ctrl->state = CT_STATE_IDLE;
    return true;
}

bool ct_controller_load_custom_recipe(ct_controller_t *ctrl, const ct_recipe_t *recipe) {
    if (ctrl == NULL || recipe == NULL || ctrl->state == CT_STATE_RUNNING || ctrl->state == CT_STATE_FAULT_LOCKOUT) {
        return false;
    }
    if (!ct_recipe_validate(recipe)) {
        return false;
    }
    ctrl->active_recipe = *recipe;
    ctrl->using_custom_recipe = true;
    ctrl->elapsed_ms = 0u;
    ctrl->remaining_ms = recipe->duration_s * 1000u;
    ctrl->degas_cycle_ms = 0u;
    ctrl->state = CT_STATE_IDLE;
    return true;
}

void ct_controller_handle_event(ct_controller_t *ctrl, ct_event_t evt, const ct_sensor_input_t *sensor) {
    if (ctrl == NULL) return;

    switch (evt) {
        case CT_EVT_NEXT_RECIPE:
            if (ctrl->state == CT_STATE_IDLE || ctrl->state == CT_STATE_COMPLETE) {
                uint8_t next = (uint8_t)((ctrl->selected_recipe_idx + 1u) % CT_RECIPE_COUNT_BUILTIN);
                ct_controller_select_builtin(ctrl, next);
                ctrl->outputs.buzzer = CT_BUZZER_CLICK;
            }
            break;

        case CT_EVT_PREV_RECIPE:
            if (ctrl->state == CT_STATE_IDLE || ctrl->state == CT_STATE_COMPLETE) {
                uint8_t prev = (ctrl->selected_recipe_idx == 0u)
                    ? (uint8_t)(CT_RECIPE_COUNT_BUILTIN - 1u)
                    : (uint8_t)(ctrl->selected_recipe_idx - 1u);
                ct_controller_select_builtin(ctrl, prev);
                ctrl->outputs.buzzer = CT_BUZZER_CLICK;
            }
            break;

        case CT_EVT_START_PAUSE:
            if (ctrl->state == CT_STATE_IDLE || ctrl->state == CT_STATE_COMPLETE) {
                if (sensor != NULL && ct_safety_evaluate(&ctrl->safety, sensor, 0u) != CT_FAULT_NONE) {
                    ctrl->state = CT_STATE_FAULT_LOCKOUT;
                    zero_outputs(&ctrl->outputs, CT_BUZZER_ALARM);
                    break;
                }
                if (sensor != NULL && !sensor->liquid_present) {
                    /* Refuse dry start immediately without waiting for splash debounce */
                    ctrl->safety.latched_fault = CT_FAULT_DRY_RUN;
                    ctrl->state = CT_STATE_FAULT_LOCKOUT;
                    zero_outputs(&ctrl->outputs, CT_BUZZER_ALARM);
                    break;
                }
                ctrl->elapsed_ms = 0u;
                ctrl->remaining_ms = ctrl->active_recipe.duration_s * 1000u;
                ctrl->degas_cycle_ms = 0u;
                ct_pid_reset(&ctrl->pid);
                ctrl->state = CT_STATE_RUNNING;
                ctrl->outputs.buzzer = CT_BUZZER_START;
            } else if (ctrl->state == CT_STATE_RUNNING) {
                ctrl->state = CT_STATE_PAUSED;
                zero_outputs(&ctrl->outputs, CT_BUZZER_CLICK);
            } else if (ctrl->state == CT_STATE_PAUSED) {
                ctrl->state = CT_STATE_RUNNING;
                ctrl->outputs.buzzer = CT_BUZZER_START;
            }
            break;

        case CT_EVT_STOP_OR_ACK:
            if (ctrl->state == CT_STATE_FAULT_LOCKOUT) {
                if (sensor != NULL && ct_safety_try_reset(&ctrl->safety, sensor)) {
                    ctrl->state = CT_STATE_IDLE;
                    ctrl->elapsed_ms = 0u;
                    ctrl->remaining_ms = ctrl->active_recipe.duration_s * 1000u;
                    zero_outputs(&ctrl->outputs, CT_BUZZER_CLICK);
                } else {
                    zero_outputs(&ctrl->outputs, CT_BUZZER_ALARM);
                }
            } else {
                ctrl->state = CT_STATE_IDLE;
                ctrl->elapsed_ms = 0u;
                ctrl->remaining_ms = ctrl->active_recipe.duration_s * 1000u;
                ct_pid_reset(&ctrl->pid);
                zero_outputs(&ctrl->outputs, CT_BUZZER_CLICK);
            }
            break;

        case CT_EVT_NONE:
        default:
            break;
    }
}

ct_outputs_t ct_controller_tick(ct_controller_t *ctrl, const ct_sensor_input_t *sensor, uint32_t dt_ms) {
    ct_outputs_t safe_zero;
    zero_outputs(&safe_zero, CT_BUZZER_OFF);
    if (ctrl == NULL || sensor == NULL) {
        return safe_zero;
    }

    ctrl->last_sensor = *sensor;

    /* Safety interlock runs unconditionally on EVERY tick */
    ct_fault_t fault = ct_safety_evaluate(&ctrl->safety, sensor, dt_ms);
    if (fault != CT_FAULT_NONE) {
        ctrl->state = CT_STATE_FAULT_LOCKOUT;
        ct_pid_reset(&ctrl->pid);
        zero_outputs(&ctrl->outputs, CT_BUZZER_ALARM);
        return ctrl->outputs;
    }

    if (ctrl->state != CT_STATE_RUNNING) {
        ct_buzzer_pattern_t bz = (ctrl->state == CT_STATE_COMPLETE) ? CT_BUZZER_COMPLETE : CT_BUZZER_OFF;
        zero_outputs(&ctrl->outputs, bz);
        return ctrl->outputs;
    }

    /* Check cycle completion */
    if (dt_ms >= ctrl->remaining_ms) {
        ctrl->elapsed_ms = ctrl->active_recipe.duration_s * 1000u;
        ctrl->remaining_ms = 0u;
        ctrl->state = CT_STATE_COMPLETE;
        ct_pid_reset(&ctrl->pid);
        zero_outputs(&ctrl->outputs, CT_BUZZER_COMPLETE);
        return ctrl->outputs;
    }

    /* Active RUNNING tick */
    bool us_on = compute_degas_ultrasonic_gate(ctrl, dt_ms);
    ctrl->elapsed_ms += dt_ms;
    ctrl->remaining_ms -= dt_ms;

    float duty = 0.0f;
    bool heat_on = false;
    if (ctrl->active_recipe.heater_enabled) {
        float sp = ctrl->active_recipe.target_temp_c;
        if (sp > ctrl->active_recipe.max_allowed_temp_c) {
            sp = ctrl->active_recipe.max_allowed_temp_c;
        }
        duty = ct_pid_update(&ctrl->pid, sp, sensor->tank_temp_c, dt_ms);
        heat_on = ct_pid_ssr_output(&ctrl->pid, duty, dt_ms);
    }

    ctrl->outputs.ssr_ultrasonic_on = us_on;
    ctrl->outputs.ssr_heater_on = heat_on;
    ctrl->outputs.led_ultrasonic_on = us_on;
    ctrl->outputs.led_heater_on = heat_on;
    ctrl->outputs.heater_duty_pct = duty;
    ctrl->outputs.buzzer = CT_BUZZER_OFF;
    return ctrl->outputs;
}

const char *ct_state_to_string(ct_state_t state) {
    switch (state) {
        case CT_STATE_IDLE:          return "IDLE";
        case CT_STATE_RUNNING:       return "RUNNING";
        case CT_STATE_PAUSED:        return "PAUSED";
        case CT_STATE_COMPLETE:      return "COMPLETE";
        case CT_STATE_FAULT_LOCKOUT: return "FAULT_LOCKOUT";
        default:                     return "UNKNOWN";
    }
}
