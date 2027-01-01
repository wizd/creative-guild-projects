#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

#include "cleantimer_types.h"
#include "controller_fsm.h"
#include "oled_ui.h"
#include "pid_heater.h"
#include "recipes.h"
#include "safety_interlock.h"

static int g_tests_run = 0;

#define RUN_TEST(fn) do { \
    printf("[RUN ] %s\n", #fn); \
    fn(); \
    g_tests_run++; \
    printf("[PASS] %s\n", #fn); \
} while (0)

static ct_sensor_input_t make_safe_sensor(float temp_c) {
    ct_sensor_input_t s = {
        .tank_temp_c = temp_c,
        .sensor_ok = true,
        .liquid_present = true,
    };
    return s;
}

static void test_builtin_recipes_validity(void) {
    assert(ct_recipes_builtin_count() == 5u);
    for (size_t i = 0; i < ct_recipes_builtin_count(); i++) {
        const ct_recipe_t *r = ct_recipes_get_builtin(i);
        assert(r != NULL);
        assert(ct_recipe_validate(r));
        assert(r->max_allowed_temp_c <= CT_TEMP_MAX_SETPOINT_C);
    }

    /* Profile 0: Glasses 3 min gentle, no heater */
    const ct_recipe_t *glasses = ct_recipes_get_builtin(0);
    assert(glasses->duration_s == 180u);
    assert(glasses->degas_mode == CT_DEGAS_NONE);
    assert(!glasses->heater_enabled);

    /* Profile 1: PCB Flux 5 min, Degas 3s ON / 1s OFF */
    const ct_recipe_t *pcb = ct_recipes_get_builtin(1);
    assert(pcb->duration_s == 300u);
    assert(pcb->degas_mode == CT_DEGAS_PULSE);
    assert(pcb->degas_on_ms == 3000u && pcb->degas_off_ms == 1000u);

    /* Profile 2: Metal Watchband/Nozzle 8 min, 45C */
    const ct_recipe_t *metal = ct_recipes_get_builtin(2);
    assert(metal->duration_s == 480u);
    assert(metal->heater_enabled);
    assert(fabsf(metal->target_temp_c - 45.0f) < 0.01f);

    /* Profile 3: SLA Resin post-wash — heater OFF by default for IPA safety */
    const ct_recipe_t *sla = ct_recipes_get_builtin(3);
    assert(sla->duration_s == 360u);
    assert(!sla->heater_enabled);
    assert(sla->max_allowed_temp_c <= 40.0f);

    /* Reject unsafe custom recipe exceeding 58C */
    ct_recipe_t bad = *metal;
    bad.target_temp_c = 62.0f;
    assert(!ct_recipe_validate(&bad));
}

static void test_pcb_flux_degas_3s_on_1s_off_duty(void) {
    ct_controller_t ctrl;
    ct_controller_init(&ctrl);
    assert(ct_controller_select_builtin(&ctrl, 1u)); /* PCB Flux */

    ct_sensor_input_t sensor = make_safe_sensor(38.0f);
    ct_controller_handle_event(&ctrl, CT_EVT_START_PAUSE, &sensor);
    assert(ctrl.state == CT_STATE_RUNNING);

    /* Simulate 120 seconds (30 full 4-second cycles) at 100ms tick resolution */
    uint32_t on_ticks = 0u;
    uint32_t off_ticks = 0u;
    for (uint32_t i = 0; i < 1200u; i++) {
        ct_outputs_t out = ct_controller_tick(&ctrl, &sensor, 100u);
        uint32_t sec_in_cycle = (i % 40u);
        if (sec_in_cycle < 30u) {
            assert(out.ssr_ultrasonic_on == true);
            on_ticks++;
        } else {
            assert(out.ssr_ultrasonic_on == false);
            off_ticks++;
        }
    }
    assert(on_ticks == 900u);
    assert(off_ticks == 300u);
    assert(ctrl.remaining_ms == 180000u);
}

static void test_two_stage_degas_transition(void) {
    ct_controller_t ctrl;
    ct_controller_init(&ctrl);
    assert(ct_controller_select_builtin(&ctrl, 4u)); /* Jewelry Deep Clean: 120s 3s/1s then 5s/1s */

    ct_sensor_input_t sensor = make_safe_sensor(40.0f);
    ct_controller_handle_event(&ctrl, CT_EVT_START_PAUSE, &sensor);

    /* Advance 120 seconds (stage 1) */
    for (int i = 0; i < 120; i++) {
        ct_controller_tick(&ctrl, &sensor, 1000u);
    }
    /* Now in stage 2 (5s ON / 1s OFF = 6s period) -> verify 5 ON, 1 OFF over next 6 seconds */
    uint32_t on_s = 0u;
    for (int i = 0; i < 6; i++) {
        ct_outputs_t out = ct_controller_tick(&ctrl, &sensor, 1000u);
        if (out.ssr_ultrasonic_on) on_s++;
    }
    assert(on_s == 5u);
}

static void test_pid_closed_loop_thermal_convergence_and_anti_windup(void) {
    ct_pid_heater_t pid;
    ct_pid_init(&pid, 12.0f, 0.25f, 4.0f, 10000u);

    /* First-order tank thermal model: ambient 22C, max heater power +0.18 C/s, heat loss 0.002*(T-22) C/s */
    float temp_c = 22.0f;
    float max_temp_seen = temp_c;
    const float target_c = 45.0f;

    for (int sec = 0; sec < 600; sec++) {
        float duty = ct_pid_update(&pid, target_c, temp_c, 1000u);
        assert(duty >= 0.0f && duty <= 100.0f);
        float heat_in = 0.18f * (duty / 100.0f);
        float heat_loss = 0.002f * (temp_c - 22.0f);
        temp_c += (heat_in - heat_loss);
        if (temp_c > max_temp_seen) max_temp_seen = temp_c;
    }

    /* Converges tightly around 45C without hazardous overshoot */
    assert(fabsf(temp_c - target_c) < 0.8f);
    assert(max_temp_seen < 48.0f);

    /* Anti-windup check: integral must stay clamped <= 100 even after long cold soak */
    ct_pid_reset(&pid);
    for (int sec = 0; sec < 500; sec++) {
        ct_pid_update(&pid, 50.0f, 15.0f, 1000u);
    }
    assert(pid.integral <= 100.0f);
    /* Immediate recovery once temp exceeds setpoint */
    float duty_hot = ct_pid_update(&pid, 50.0f, 52.0f, 1000u);
    assert(duty_hot < 5.0f);
}

static void test_over_temp_60c_hard_cutoff_and_lockout(void) {
    ct_controller_t ctrl;
    ct_controller_init(&ctrl);
    assert(ct_controller_select_builtin(&ctrl, 2u)); /* Metal 45C */

    ct_sensor_input_t sensor = make_safe_sensor(44.0f);
    ct_controller_handle_event(&ctrl, CT_EVT_START_PAUSE, &sensor);
    ct_outputs_t out = ct_controller_tick(&ctrl, &sensor, 100u);
    assert(ctrl.state == CT_STATE_RUNNING);
    assert(out.ssr_ultrasonic_on == true);

    /* Sudden thermal runaway to 60.0 C -> MUST cut both SSRs immediately on first tick */
    sensor.tank_temp_c = 60.0f;
    out = ct_controller_tick(&ctrl, &sensor, 100u);
    assert(ctrl.state == CT_STATE_FAULT_LOCKOUT);
    assert(ctrl.safety.latched_fault == CT_FAULT_OVER_TEMP);
    assert(out.ssr_ultrasonic_on == false);
    assert(out.ssr_heater_on == false);
    assert(out.buzzer == CT_BUZZER_ALARM);

    /* Reset attempt while still hot (57.0 C >= 55.0 C recovery threshold) MUST be rejected */
    sensor.tank_temp_c = 57.0f;
    ct_controller_handle_event(&ctrl, CT_EVT_STOP_OR_ACK, &sensor);
    assert(ctrl.state == CT_STATE_FAULT_LOCKOUT);

    /* Cooled to 52.0 C (< 55.0 C) + explicit user ACK -> safely returns to IDLE */
    sensor.tank_temp_c = 52.0f;
    ct_controller_handle_event(&ctrl, CT_EVT_STOP_OR_ACK, &sensor);
    assert(ctrl.state == CT_STATE_IDLE);
    assert(ctrl.safety.latched_fault == CT_FAULT_NONE);
}

static void test_dry_run_float_switch_interlock(void) {
    ct_controller_t ctrl;
    ct_controller_init(&ctrl);
    assert(ct_controller_select_builtin(&ctrl, 0u));

    /* Refuses to start dry */
    ct_sensor_input_t dry = { .tank_temp_c = 25.0f, .sensor_ok = true, .liquid_present = false };
    ct_controller_handle_event(&ctrl, CT_EVT_START_PAUSE, &dry);
    assert(ctrl.state == CT_STATE_FAULT_LOCKOUT);
    assert(ctrl.safety.latched_fault == CT_FAULT_DRY_RUN);

    /* Refill & reset */
    ct_sensor_input_t wet = make_safe_sensor(25.0f);
    ct_controller_handle_event(&ctrl, CT_EVT_STOP_OR_ACK, &wet);
    assert(ctrl.state == CT_STATE_IDLE);

    /* Start wet -> brief 100ms splash does NOT false-trip, sustained 300ms dry DOES trip */
    ct_controller_handle_event(&ctrl, CT_EVT_START_PAUSE, &wet);
    ct_outputs_t out = ct_controller_tick(&ctrl, &dry, 100u);
    assert(ctrl.state == CT_STATE_RUNNING);
    out = ct_controller_tick(&ctrl, &wet, 100u); /* splash recovered */
    assert(ctrl.state == CT_STATE_RUNNING);

    /* Now real drain: 3 x 100ms = 300ms -> trips immediately */
    ct_controller_tick(&ctrl, &dry, 100u);
    ct_controller_tick(&ctrl, &dry, 100u);
    out = ct_controller_tick(&ctrl, &dry, 100u);
    assert(ctrl.state == CT_STATE_FAULT_LOCKOUT);
    assert(ctrl.safety.latched_fault == CT_FAULT_DRY_RUN);
    assert(out.ssr_ultrasonic_on == false);
    assert(out.ssr_heater_on == false);
}

static void test_sensor_fault_and_pause_resume_and_oled(void) {
    ct_controller_t ctrl;
    ct_controller_init(&ctrl);
    ct_sensor_input_t sensor = make_safe_sensor(24.5f);

    /* Encoder navigation */
    ct_controller_handle_event(&ctrl, CT_EVT_NEXT_RECIPE, &sensor);
    assert(ctrl.selected_recipe_idx == 1u);
    ct_controller_handle_event(&ctrl, CT_EVT_PREV_RECIPE, &sensor);
    assert(ctrl.selected_recipe_idx == 0u);

    /* Start -> run 10s -> Pause -> stays paused -> Resume -> Complete */
    ct_controller_handle_event(&ctrl, CT_EVT_START_PAUSE, &sensor);
    for (int i = 0; i < 10; i++) ct_controller_tick(&ctrl, &sensor, 1000u);
    assert(ctrl.remaining_ms == 170000u);

    ct_controller_handle_event(&ctrl, CT_EVT_START_PAUSE, &sensor);
    assert(ctrl.state == CT_STATE_PAUSED);
    ct_outputs_t paused_out = ct_controller_tick(&ctrl, &sensor, 5000u);
    assert(!paused_out.ssr_ultrasonic_on && !paused_out.ssr_heater_on);
    assert(ctrl.remaining_ms == 170000u);

    /* OLED formatting check */
    ct_oled_frame_t frame;
    ct_oled_format_frame(&ctrl, &frame);
    assert(strstr(frame.line1, "02:50") != NULL);
    assert(strstr(frame.line2, "24.5C") != NULL);

    /* Sensor disconnect mid-run immediately trips FAULT_SENSOR_ERROR */
    ct_controller_handle_event(&ctrl, CT_EVT_START_PAUSE, &sensor);
    ct_sensor_input_t broken = { .tank_temp_c = NAN, .sensor_ok = false, .liquid_present = true };
    ct_outputs_t fault_out = ct_controller_tick(&ctrl, &broken, 100u);
    assert(ctrl.state == CT_STATE_FAULT_LOCKOUT);
    assert(ctrl.safety.latched_fault == CT_FAULT_SENSOR_ERROR);
    assert(!fault_out.ssr_ultrasonic_on && !fault_out.ssr_heater_on);
}

int main(void) {
    RUN_TEST(test_builtin_recipes_validity);
    RUN_TEST(test_pcb_flux_degas_3s_on_1s_off_duty);
    RUN_TEST(test_two_stage_degas_transition);
    RUN_TEST(test_pid_closed_loop_thermal_convergence_and_anti_windup);
    RUN_TEST(test_over_temp_60c_hard_cutoff_and_lockout);
    RUN_TEST(test_dry_run_float_switch_interlock);
    RUN_TEST(test_sensor_fault_and_pause_resume_and_oled);
    printf("\nAll %d CleanTimer Ultra firmware unit test suites PASSED!\n", g_tests_run);
    return 0;
}
