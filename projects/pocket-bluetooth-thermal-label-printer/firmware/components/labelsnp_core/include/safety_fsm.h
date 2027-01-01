#ifndef LABELSNP_SAFETY_FSM_H
#define LABELSNP_SAFETY_FSM_H

#include <stdint.h>
#include <stdbool.h>
#include "labelsnp_config.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    LS_SAFETY_OK = 0,
    LS_SAFETY_THROTTLED,
    LS_SAFETY_FAULT_OVERHEAT,
    LS_SAFETY_FAULT_NTC_SENSOR,
    LS_SAFETY_FAULT_PAPER_OUT,
    LS_SAFETY_FAULT_LID_OPEN,
    LS_SAFETY_FAULT_VBAT_LOW
} ls_safety_state_t;

typedef struct {
    uint16_t ntc_adc_raw;   /* 12-bit ADC (0..4095) */
    uint16_t vbat_mv;       /* Battery voltage in mV */
    uint16_t vh_mv;         /* Boost rail voltage in mV */
    bool paper_present;     /* True when reflective optical sensor sees paper */
    bool lid_closed;        /* True when lid interlock switch is closed */
} ls_sensor_sample_t;

typedef struct {
    ls_safety_state_t state;
    int16_t head_temp_cx10;     /* Calculated head temperature in 0.1 C */
    bool vh_enable;             /* Output command for VH_EN_MCU */
    bool allow_strobe;          /* Safe to fire thermal strobes */
    bool allow_motor;           /* Safe to step paper motor */
    uint8_t paper_out_debounce; /* Consecutive missing-paper samples */
    bool overheat_latched;      /* Hysteresis latch until temp < 50.0 C */
} ls_safety_fsm_t;

typedef enum {
    LS_ALIGN_IDLE = 0,
    LS_ALIGN_SEEKING_GAP,
    LS_ALIGN_EXITING_GAP,
    LS_ALIGN_ADVANCING_TOF,
    LS_ALIGN_DONE,
    LS_ALIGN_FAULT_TIMEOUT
} ls_gap_align_state_t;

typedef struct {
    ls_gap_align_state_t state;
    uint16_t steps_taken;
    uint16_t max_search_steps;
    uint16_t tof_offset_steps;
    uint16_t tof_remaining;
    uint8_t gap_confirm_cnt;
} ls_gap_align_t;

/**
 * Convert 12-bit ADC reading from voltage divider (3V3 -> R_pullup -> ADC -> R_ntc -> GND)
 * to temperature in tenths of degrees Celsius.
 * Sets *sensor_fault = true on open/short circuit (ADC < 30 or ADC > 4065).
 */
int16_t ls_ntc_adc_to_cx10(uint16_t adc_raw, uint32_t pullup_ohm, uint32_t r25_ohm,
                           uint32_t beta_k, bool *sensor_fault);

void ls_safety_init(ls_safety_fsm_t *fsm);
ls_safety_state_t ls_safety_step(ls_safety_fsm_t *fsm, const ls_sensor_sample_t *sample);

void ls_gap_align_start(ls_gap_align_t *al, uint16_t max_search_steps, uint16_t tof_offset_steps);
ls_gap_align_state_t ls_gap_align_step(ls_gap_align_t *al, bool optical_gap_detected);

#ifdef __cplusplus
}
#endif

#endif /* LABELSNP_SAFETY_FSM_H */
