#include "safety_fsm.h"
#include <math.h>
#include <string.h>

int16_t ls_ntc_adc_to_cx10(uint16_t adc_raw, uint32_t pullup_ohm, uint32_t r25_ohm,
                           uint32_t beta_k, bool *sensor_fault) {
    if (sensor_fault) {
        *sensor_fault = false;
    }
    if (adc_raw < 30U || adc_raw > 4065U || pullup_ohm == 0U || r25_ohm == 0U || beta_k == 0U) {
        if (sensor_fault) {
            *sensor_fault = true;
        }
        return 9990; /* Fail-safe high temperature */
    }
    double r_ntc = (double)pullup_ohm * (double)adc_raw / (4095.0 - (double)adc_raw);
    double inv_t = (1.0 / 298.15) + (log(r_ntc / (double)r25_ohm) / (double)beta_k);
    double temp_c = (1.0 / inv_t) - 273.15;
    if (temp_c < -40.0 || temp_c > 150.0) {
        if (sensor_fault) {
            *sensor_fault = true;
        }
        return 9990;
    }
    return (int16_t)llround(temp_c * 10.0);
}

void ls_safety_init(ls_safety_fsm_t *fsm) {
    memset(fsm, 0, sizeof(*fsm));
    fsm->state = LS_SAFETY_OK;
    fsm->head_temp_cx10 = 250;
}

ls_safety_state_t ls_safety_step(ls_safety_fsm_t *fsm, const ls_sensor_sample_t *sample) {
    bool ntc_fault = false;
    fsm->head_temp_cx10 = ls_ntc_adc_to_cx10(sample->ntc_adc_raw, 30000U, 30000U, 3950U, &ntc_fault);

    /* Update paper-out debounce (3 consecutive absent samples to ignore die-cut label gaps) */
    if (!sample->paper_present) {
        if (fsm->paper_out_debounce < 3U) {
            fsm->paper_out_debounce++;
        }
    } else {
        fsm->paper_out_debounce = 0U;
    }

    /* Update overheat hysteresis latch */
    if (!ntc_fault) {
        if (fsm->head_temp_cx10 >= LABELSNP_TEMP_SHUTDOWN_CX10) {
            fsm->overheat_latched = true;
        } else if (fsm->head_temp_cx10 <= LABELSNP_TEMP_RECOVER_CX10) {
            fsm->overheat_latched = false;
        }
    }

    /* Fail-safe defaults */
    fsm->vh_enable = false;
    fsm->allow_strobe = false;
    fsm->allow_motor = false;

    /* Priority order of protection faults */
    if (!sample->lid_closed) {
        fsm->state = LS_SAFETY_FAULT_LID_OPEN;
        return fsm->state;
    }
    if (ntc_fault) {
        fsm->state = LS_SAFETY_FAULT_NTC_SENSOR;
        return fsm->state;
    }
    if (fsm->overheat_latched) {
        fsm->state = LS_SAFETY_FAULT_OVERHEAT;
        return fsm->state;
    }
    if (sample->vbat_mv < LABELSNP_VBAT_CUTOFF_MV) {
        fsm->state = LS_SAFETY_FAULT_VBAT_LOW;
        return fsm->state;
    }
    if (fsm->paper_out_debounce >= 3U) {
        fsm->state = LS_SAFETY_FAULT_PAPER_OUT;
        return fsm->state;
    }

    /* Safe to enable VH and print */
    fsm->vh_enable = true;
    fsm->allow_strobe = true;
    fsm->allow_motor = true;

    if (fsm->head_temp_cx10 >= LABELSNP_TEMP_THROTTLE_CX10) {
        fsm->state = LS_SAFETY_THROTTLED;
    } else {
        fsm->state = LS_SAFETY_OK;
    }
    return fsm->state;
}

void ls_gap_align_start(ls_gap_align_t *al, uint16_t max_search_steps, uint16_t tof_offset_steps) {
    memset(al, 0, sizeof(*al));
    al->state = LS_ALIGN_SEEKING_GAP;
    al->max_search_steps = max_search_steps;
    al->tof_offset_steps = tof_offset_steps;
}

ls_gap_align_state_t ls_gap_align_step(ls_gap_align_t *al, bool optical_gap_detected) {
    if (al->state == LS_ALIGN_DONE || al->state == LS_ALIGN_FAULT_TIMEOUT || al->state == LS_ALIGN_IDLE) {
        return al->state;
    }

    al->steps_taken++;
    if (al->state == LS_ALIGN_SEEKING_GAP) {
        if (optical_gap_detected) {
            al->gap_confirm_cnt++;
            if (al->gap_confirm_cnt >= 2U) {
                al->state = LS_ALIGN_EXITING_GAP;
                al->gap_confirm_cnt = 0U;
            }
        } else {
            al->gap_confirm_cnt = 0U;
        }
        if (al->steps_taken >= al->max_search_steps && al->state == LS_ALIGN_SEEKING_GAP) {
            al->state = LS_ALIGN_FAULT_TIMEOUT;
        }
    } else if (al->state == LS_ALIGN_EXITING_GAP) {
        if (!optical_gap_detected) {
            al->gap_confirm_cnt++;
            if (al->gap_confirm_cnt >= 2U) {
                al->tof_remaining = al->tof_offset_steps;
                al->state = (al->tof_remaining == 0U) ? LS_ALIGN_DONE : LS_ALIGN_ADVANCING_TOF;
            }
        } else {
            al->gap_confirm_cnt = 0U;
        }
        if (al->steps_taken >= al->max_search_steps && al->state == LS_ALIGN_EXITING_GAP) {
            al->state = LS_ALIGN_FAULT_TIMEOUT;
        }
    } else if (al->state == LS_ALIGN_ADVANCING_TOF) {
        if (al->tof_remaining > 0U) {
            al->tof_remaining--;
        }
        if (al->tof_remaining == 0U) {
            al->state = LS_ALIGN_DONE;
        }
    }

    return al->state;
}
