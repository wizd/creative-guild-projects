#ifndef LABELSNP_THERMAL_PLANNER_H
#define LABELSNP_THERMAL_PLANNER_H

#include <stdint.h>
#include <stdbool.h>
#include "labelsnp_config.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    uint8_t strobe_mask;    /* Bitmask of STB1..STB6 (bits 0..5) active in this phase */
    uint16_t active_dots;   /* Total black dots fired simultaneously in this phase */
    uint16_t pulse_us;      /* Compensated heating pulse width (microseconds) */
    uint16_t cool_us;       /* Post-phase cooldown delay (microseconds) */
} ls_heat_phase_t;

typedef struct {
    uint8_t phase_count;    /* 0 (blank line) up to 6 */
    ls_heat_phase_t phases[LABELSNP_STROBE_GROUPS];
    uint16_t total_dots;
    uint16_t max_phase_dots;
    uint32_t total_time_us;
} ls_line_plan_t;

typedef struct {
    uint16_t base_pulse_us;      /* Base pulse at 7.4V, 25C (default 900 us) */
    uint16_t base_cool_us;       /* Base cooldown (default 250 us) */
    uint16_t max_dots_nominal;   /* Max simultaneous dots when VBAT healthy (default 128) */
    uint8_t history_reduce_pct;  /* Pulse reduction % when >50% of dots were also hot on prev line */
} ls_thermal_cfg_t;

typedef struct {
    ls_thermal_cfg_t cfg;
    uint8_t prev_line[LABELSNP_LINE_BYTES];
    bool has_prev_line;
} ls_thermal_planner_t;

void ls_thermal_planner_init(ls_thermal_planner_t *tp, const ls_thermal_cfg_t *cfg);
void ls_thermal_planner_reset_history(ls_thermal_planner_t *tp);

/**
 * Plan partitioned multi-phase strobe firing for a 384-dot line to prevent
 * 1S 18650 voltage droop while maintaining uniform print optical density.
 */
void ls_thermal_plan_line(ls_thermal_planner_t *tp,
                          const uint8_t line[LABELSNP_LINE_BYTES],
                          uint16_t vbat_mv,
                          uint16_t vh_mv,
                          int16_t head_temp_cx10,
                          ls_line_plan_t *out_plan);

#ifdef __cplusplus
}
#endif

#endif /* LABELSNP_THERMAL_PLANNER_H */
