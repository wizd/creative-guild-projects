#include "sequencer.h"

#include <string.h>

void ps_seq_init(ps_sequencer_t *seq) {
    memset(seq, 0, sizeof(*seq));
    seq->pattern.bpm = 124.0f;
    seq->pattern.swing_pct = 24;
    for (int t = 0; t < PS_NUM_TRACKS; ++t) {
        for (int s = 0; s < PS_NUM_STEPS; ++s) {
            seq->pattern.steps[t][s] = (ps_step_t){
                .active = false,
                .accent = false,
                .note = (uint8_t)(t == PS_TRACK_DRUM ? 36 : (t == PS_TRACK_FM_BASS ? 36 : 60)),
                .velocity = 100,
                .gate_7 = 80,
                .chord_type = PS_CHORD_MIN7,
            };
        }
    }
}

void ps_seq_load_demo_pattern(ps_sequencer_t *seq) {
    ps_seq_init(seq);
    seq->pattern.bpm = 124.0f;
    seq->pattern.swing_pct = 28;

    /* Track 0: Punchy 4-on-the-floor + syncopated snare/hats/clap */
    static const uint8_t drum_notes[16] = {
        36, 42, 42, 42, 38, 42, 46, 42,
        36, 42, 36, 42, 38, 42, 39, 46
    };
    static const uint8_t drum_vels[16] = {
        122, 72, 84, 65, 118, 70, 92, 68,
        120, 74, 102, 66, 120, 72, 108, 95
    };
    for (int s = 0; s < 16; ++s) {
        seq->pattern.steps[PS_TRACK_DRUM][s] = (ps_step_t){
            .active = true, .accent = (s % 4 == 0),
            .note = drum_notes[s], .velocity = drum_vels[s], .gate_7 = 64, .chord_type = 0
        };
    }

    /* Track 1: 2-OP FM Bass in D minor (D2=38, F2=41, G2=43, A2=45, C3=48) */
    static const int8_t bass_notes[16] = {
        38, -1, 38, 41, -1, 38, 43, -1,
        45, -1, 43, -1, 41, 43, 38, -1
    };
    for (int s = 0; s < 16; ++s) {
        if (bass_notes[s] >= 0) {
            seq->pattern.steps[PS_TRACK_FM_BASS][s] = (ps_step_t){
                .active = true, .accent = (s == 0 || s == 8),
                .note = (uint8_t)bass_notes[s], .velocity = (uint8_t)(s % 4 == 0 ? 115 : 96),
                .gate_7 = 78, .chord_type = 0
            };
        }
    }

    /* Track 2: PolyBLEP Lead riff in D minor pentatonic */
    static const int8_t lead_notes[16] = {
        -1, -1, 69, -1, 72, -1, 74, 72,
        -1, 69, -1, 65, 69, -1, 62, -1
    };
    for (int s = 0; s < 16; ++s) {
        if (lead_notes[s] >= 0) {
            seq->pattern.steps[PS_TRACK_LEAD][s] = (ps_step_t){
                .active = true, .accent = (s == 6),
                .note = (uint8_t)lead_notes[s], .velocity = 94, .gate_7 = 74, .chord_type = 0
            };
        }
    }

    /* Track 3: 4-Voice Warm Chords (Dm7 -> BbMaj7 -> Gm7 -> A7) */
    static const struct { int step; uint8_t root; uint8_t type; } chords[4] = {
        {0, 50, PS_CHORD_MIN7},
        {4, 46, PS_CHORD_MAJ7},
        {8, 55, PS_CHORD_MIN7},
        {12, 57, PS_CHORD_DOM7},
    };
    for (int i = 0; i < 4; ++i) {
        int s = chords[i].step;
        seq->pattern.steps[PS_TRACK_CHORD][s] = (ps_step_t){
            .active = true, .accent = (i == 0),
            .note = chords[i].root, .velocity = 86, .gate_7 = 115, .chord_type = chords[i].type
        };
    }
}

void ps_seq_set_bpm(ps_sequencer_t *seq, float bpm) {
    if (bpm < PS_BPM_MIN) bpm = PS_BPM_MIN;
    if (bpm > PS_BPM_MAX) bpm = PS_BPM_MAX;
    seq->pattern.bpm = bpm;
}

void ps_seq_set_swing(ps_sequencer_t *seq, uint8_t swing_pct) {
    if (swing_pct > PS_SWING_MAX) swing_pct = PS_SWING_MAX;
    seq->pattern.swing_pct = swing_pct;
}

void ps_seq_start(ps_sequencer_t *seq) {
    seq->playing = true;
    seq->current_step = 0;
    seq->sample_accum = 0.0;
}

void ps_seq_stop(ps_sequencer_t *seq) {
    seq->playing = false;
}

double ps_seq_step_duration_samples(const ps_sequencer_t *seq, uint8_t step_idx, uint32_t sample_rate) {
    /* 16th note nominal duration = (60 / bpm) / 4 seconds */
    double base = ((60.0 / (double)seq->pattern.bpm) * 0.25) * (double)sample_rate;
    /* Swing shifts odd steps later: even step lengthens by +delta, odd step shortens by -delta */
    double swing_ratio = ((double)seq->pattern.swing_pct / 100.0) * 0.33;
    return (step_idx & 1u) == 0u ? base * (1.0 + swing_ratio) : base * (1.0 - swing_ratio);
}

static void trigger_step(ps_sequencer_t *seq, ps_dsp_t *dsp, uint8_t step_idx, double step_dur) {
    seq->total_steps_triggered++;
    for (int t = 0; t < PS_NUM_TRACKS; ++t) {
        const ps_step_t *st = &seq->pattern.steps[t][step_idx];
        if (!st->active) continue;
        uint8_t vel = st->velocity;
        if (st->accent) {
            int boosted = (int)vel + 18;
            vel = (uint8_t)(boosted > 127 ? 127 : boosted);
        }
        float gate_frac = 0.10f + (st->gate_7 / 127.0f) * 0.90f;
        uint32_t gate_samples = (uint32_t)(step_dur * (double)gate_frac);
        if (gate_samples < 256) gate_samples = 256;

        if (t == PS_TRACK_DRUM) {
            ps_dsp_trigger_drum(dsp, st->note, vel);
        } else if (t == PS_TRACK_FM_BASS) {
            ps_dsp_trigger_fm_bass(dsp, st->note, vel, gate_samples);
        } else if (t == PS_TRACK_LEAD) {
            ps_dsp_trigger_lead(dsp, st->note, vel, gate_samples);
        } else if (t == PS_TRACK_CHORD) {
            ps_dsp_trigger_chord(dsp, st->note, st->chord_type, vel, gate_samples * 3u);
        }
    }
}

void ps_seq_process_i16(ps_sequencer_t *seq, ps_dsp_t *dsp, int16_t *out_interleaved, uint32_t num_frames) {
    uint32_t pos = 0;
    while (pos < num_frames) {
        if (!seq->playing) {
            ps_dsp_render_i16(dsp, &out_interleaved[pos * 2], num_frames - pos);
            break;
        }
        double step_dur = ps_seq_step_duration_samples(seq, seq->current_step, dsp->sample_rate);
        if (seq->sample_accum <= 0.0001) {
            trigger_step(seq, dsp, seq->current_step, step_dur);
        }
        double rem = step_dur - seq->sample_accum;
        uint32_t todo = (rem < 1.0) ? 1u : (uint32_t)rem;
        if (todo > num_frames - pos) todo = num_frames - pos;

        ps_dsp_render_i16(dsp, &out_interleaved[pos * 2], todo);
        pos += todo;
        seq->sample_accum += (double)todo;

        if (seq->sample_accum >= step_dur - 0.5) {
            seq->sample_accum -= step_dur;
            if (seq->sample_accum < 0.0) seq->sample_accum = 0.0;
            seq->current_step = (uint8_t)((seq->current_step + 1u) & 15u);
        }
    }
}
