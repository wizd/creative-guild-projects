#ifndef POCKETSYNTH_SEQUENCER_H
#define POCKETSYNTH_SEQUENCER_H

#include "dsp_engine.h"
#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define PS_NUM_STEPS    16
#define PS_BPM_MIN      60.0f
#define PS_BPM_MAX      200.0f
#define PS_SWING_MAX    75

typedef struct {
    bool    active;
    bool    accent;
    uint8_t note;        /* MIDI note 0..127 (or drum voice for Track 0) */
    uint8_t velocity;    /* 1..127 */
    uint8_t gate_7;      /* 1..127 (maps to 10%..100% of step length) */
    uint8_t chord_type;  /* ps_chord_type_t (0..5) used by Track 3 */
} ps_step_t;

typedef struct {
    float     bpm;        /* 60.0 .. 200.0 */
    uint8_t   swing_pct;  /* 0 .. 75 */
    ps_step_t steps[PS_NUM_TRACKS][PS_NUM_STEPS];
} ps_pattern_t;

typedef struct {
    ps_pattern_t pattern;
    bool         playing;
    uint8_t      current_step;
    double       sample_accum;
    uint32_t     total_steps_triggered;
} ps_sequencer_t;

void     ps_seq_init(ps_sequencer_t *seq);
void     ps_seq_load_demo_pattern(ps_sequencer_t *seq);
void     ps_seq_set_bpm(ps_sequencer_t *seq, float bpm);
void     ps_seq_set_swing(ps_sequencer_t *seq, uint8_t swing_pct);
void     ps_seq_start(ps_sequencer_t *seq);
void     ps_seq_stop(ps_sequencer_t *seq);
double   ps_seq_step_duration_samples(const ps_sequencer_t *seq, uint8_t step_idx, uint32_t sample_rate);
void     ps_seq_process_i16(ps_sequencer_t *seq, ps_dsp_t *dsp, int16_t *out_interleaved, uint32_t num_frames);

#ifdef __cplusplus
}
#endif

#endif /* POCKETSYNTH_SEQUENCER_H */
