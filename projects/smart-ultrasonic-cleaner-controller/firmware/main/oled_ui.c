#include "oled_ui.h"
#include <stdio.h>
#include <string.h>

void ct_oled_format_frame(const ct_controller_t *ctrl, ct_oled_frame_t *frame) {
    if (ctrl == NULL || frame == NULL) return;
    memset(frame, 0, sizeof(*frame));

    uint32_t rem_s = (ctrl->remaining_ms + 999u) / 1000u;
    uint32_t mm = rem_s / 60u;
    uint32_t ss = rem_s % 60u;
    uint32_t total_ms = ctrl->active_recipe.duration_s * 1000u;
    frame->progress_pct = (total_ms > 0u)
        ? (uint8_t)((ctrl->elapsed_ms * 100u) / total_ms)
        : 0u;

    snprintf(frame->line0, sizeof(frame->line0), "%.14s [%c]",
             ctrl->active_recipe.name,
             ct_state_to_string(ctrl->state)[0]);

    if (ctrl->state == CT_STATE_FAULT_LOCKOUT) {
        snprintf(frame->line1, sizeof(frame->line1), "!! FAULT LOCKOUT !!");
        snprintf(frame->line2, sizeof(frame->line2), "ERR: %.15s",
                 ct_fault_to_string(ctrl->safety.latched_fault));
        snprintf(frame->line3, sizeof(frame->line3), "SSR OFF  T:%.1fC",
                 (double)ctrl->last_sensor.tank_temp_c);
        return;
    }

    const char *pulse_tag = (ctrl->active_recipe.degas_mode == CT_DEGAS_NONE)
        ? "CONT"
        : (ctrl->outputs.ssr_ultrasonic_on ? "DG:ON" : "DG:--");

    snprintf(frame->line1, sizeof(frame->line1), "%02lu:%02lu   %s",
             (unsigned long)mm, (unsigned long)ss, pulse_tag);

    if (ctrl->active_recipe.heater_enabled) {
        snprintf(frame->line2, sizeof(frame->line2), "T:%4.1fC -> %2.0fC",
                 (double)ctrl->last_sensor.tank_temp_c,
                 (double)ctrl->active_recipe.target_temp_c);
    } else {
        snprintf(frame->line2, sizeof(frame->line2), "T:%4.1fC  HEAT:OFF",
                 (double)ctrl->last_sensor.tank_temp_c);
    }

    snprintf(frame->line3, sizeof(frame->line3), "US:%s HT:%s LV:%s",
             ctrl->outputs.ssr_ultrasonic_on ? "1" : "0",
             ctrl->outputs.ssr_heater_on ? "1" : "0",
             ctrl->last_sensor.liquid_present ? "OK" : "LO");
}
