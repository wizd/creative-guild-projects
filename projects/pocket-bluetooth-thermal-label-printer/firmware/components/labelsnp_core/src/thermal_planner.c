#include "thermal_planner.h"
#include "bitmap_packer.h"
#include <string.h>

void ls_thermal_planner_init(ls_thermal_planner_t *tp, const ls_thermal_cfg_t *cfg) {
    memset(tp, 0, sizeof(*tp));
    if (cfg) {
        tp->cfg = *cfg;
    } else {
        tp->cfg.base_pulse_us = LABELSNP_DEFAULT_PULSE_US;
        tp->cfg.base_cool_us = LABELSNP_DEFAULT_COOL_US;
        tp->cfg.max_dots_nominal = 128U;
        tp->cfg.history_reduce_pct = 20U;
    }
}

void ls_thermal_planner_reset_history(ls_thermal_planner_t *tp) {
    memset(tp->prev_line, 0, sizeof(tp->prev_line));
    tp->has_prev_line = false;
}

static uint16_t compute_pulse_us(const ls_thermal_planner_t *tp,
                                 uint16_t vh_mv,
                                 int16_t head_temp_cx10,
                                 bool high_history_overlap) {
    /* 1. Voltage-squared constant-energy compensation: t = t_base * (7400 / vh)^2 */
    uint32_t v = (vh_mv < 5000U) ? 5000U : ((vh_mv > 9000U) ? 9000U : vh_mv);
    uint64_t num = (uint64_t)tp->cfg.base_pulse_us * (uint64_t)LABELSNP_VH_NOMINAL_MV * (uint64_t)LABELSNP_VH_NOMINAL_MV;
    uint64_t den = (uint64_t)v * (uint64_t)v;
    uint32_t pulse = (uint32_t)(num / den);

    /* Clamp voltage compensation to [0.65x, 1.50x] of base pulse */
    uint32_t min_p = ((uint32_t)tp->cfg.base_pulse_us * 65U) / 100U;
    uint32_t max_p = ((uint32_t)tp->cfg.base_pulse_us * 150U) / 100U;
    if (pulse < min_p) pulse = min_p;
    if (pulse > max_p) pulse = max_p;

    /* 2. Temperature derating above 25.0 C (-0.6% per deg C) */
    if (head_temp_cx10 > 250) {
        int32_t delta_c = (head_temp_cx10 - 250) / 10;
        if (delta_c > 45) delta_c = 45;
        int32_t factor_permille = 1000 - delta_c * 6;
        if (factor_permille < 700) factor_permille = 700;
        pulse = (uint32_t)((pulse * (uint32_t)factor_permille) / 1000U);
    }

    /* 3. Previous-line thermal history compensation */
    if (high_history_overlap && tp->cfg.history_reduce_pct > 0U && tp->cfg.history_reduce_pct <= 40U) {
        pulse = (uint32_t)((pulse * (100U - tp->cfg.history_reduce_pct)) / 100U);
    }

    return (uint16_t)pulse;
}

void ls_thermal_plan_line(ls_thermal_planner_t *tp,
                          const uint8_t line[LABELSNP_LINE_BYTES],
                          uint16_t vbat_mv,
                          uint16_t vh_mv,
                          int16_t head_temp_cx10,
                          ls_line_plan_t *out_plan) {
    memset(out_plan, 0, sizeof(*out_plan));

    /* Dynamic anti-droop dot ceiling based on 1S 18650 battery voltage */
    uint16_t dot_budget = tp->cfg.max_dots_nominal;
    if (vbat_mv < LABELSNP_VBAT_DERATE_MV) {
        if (dot_budget > 64U) dot_budget = 64U;
    } else if (vbat_mv < 3850U) {
        if (dot_budget > 96U) dot_budget = 96U;
    }
    if (dot_budget < LABELSNP_DOTS_PER_GROUP) {
        dot_budget = LABELSNP_DOTS_PER_GROUP; /* At least 1 group of 64 dots */
    }

    uint16_t group_dots[LABELSNP_STROBE_GROUPS];
    uint16_t total_dots = 0U;
    uint16_t overlap_dots = 0U;

    for (uint8_t g = 0U; g < LABELSNP_STROBE_GROUPS; ++g) {
        group_dots[g] = ls_popcount_group(line, g);
        total_dots = (uint16_t)(total_dots + group_dots[g]);
    }

    if (tp->has_prev_line && total_dots > 0U) {
        uint8_t overlap_line[LABELSNP_LINE_BYTES];
        for (size_t i = 0U; i < LABELSNP_LINE_BYTES; ++i) {
            overlap_line[i] = (uint8_t)(line[i] & tp->prev_line[i]);
        }
        overlap_dots = ls_popcount_line(overlap_line);
    }

    bool high_history = (total_dots > 0U) && ((uint32_t)overlap_dots * 2U >= (uint32_t)total_dots);
    uint16_t pulse_us = compute_pulse_us(tp, vh_mv, head_temp_cx10, high_history);
    uint16_t cool_us = tp->cfg.base_cool_us;
    if (head_temp_cx10 >= LABELSNP_TEMP_THROTTLE_CX10) {
        cool_us = (uint16_t)(cool_us * 2U); /* Extra thermal relief in throttle zone */
    }

    /* Greedy bin-packing of non-empty strobe groups (0..5) into sequential phases */
    uint8_t cur_mask = 0U;
    uint16_t cur_dots = 0U;

    for (uint8_t g = 0U; g < LABELSNP_STROBE_GROUPS; ++g) {
        uint16_t gd = group_dots[g];
        if (gd == 0U) {
            continue; /* Skip completely blank strobe groups */
        }
        if (cur_mask != 0U && (uint16_t)(cur_dots + gd) > dot_budget) {
            ls_heat_phase_t *ph = &out_plan->phases[out_plan->phase_count++];
            ph->strobe_mask = cur_mask;
            ph->active_dots = cur_dots;
            ph->pulse_us = pulse_us;
            ph->cool_us = cool_us;
            if (cur_dots > out_plan->max_phase_dots) {
                out_plan->max_phase_dots = cur_dots;
            }
            out_plan->total_time_us += (uint32_t)pulse_us + (uint32_t)cool_us;
            cur_mask = 0U;
            cur_dots = 0U;
        }
        cur_mask |= (uint8_t)(1U << g);
        cur_dots = (uint16_t)(cur_dots + gd);
    }

    if (cur_mask != 0U) {
        ls_heat_phase_t *ph = &out_plan->phases[out_plan->phase_count++];
        ph->strobe_mask = cur_mask;
        ph->active_dots = cur_dots;
        ph->pulse_us = pulse_us;
        ph->cool_us = cool_us;
        if (cur_dots > out_plan->max_phase_dots) {
            out_plan->max_phase_dots = cur_dots;
        }
        out_plan->total_time_us += (uint32_t)pulse_us + (uint32_t)cool_us;
    }

    out_plan->total_dots = total_dots;
    memcpy(tp->prev_line, line, LABELSNP_LINE_BYTES);
    tp->has_prev_line = true;
}
