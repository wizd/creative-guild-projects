#include "dsp_engine.h"

#include <math.h>
#include <string.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

static inline float clampf(float v, float lo, float hi) {
    return v < lo ? lo : (v > hi ? hi : v);
}

static inline float fast_noise(ps_dsp_t *dsp) {
    /* Xorshift32 PRNG mapped to [-1.0, 1.0] */
    uint32_t x = dsp->rng_state;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    dsp->rng_state = x;
    return ((float)(int32_t)x) * (1.0f / 2147483648.0f);
}

static inline float poly_blep(float t, float dt) {
    if (t < dt) {
        float x = t / dt;
        return x + x - x * x - 1.0f;
    } else if (t > 1.0f - dt) {
        float x = (t - 1.0f) / dt;
        return x * x + x + x + 1.0f;
    }
    return 0.0f;
}

static inline float osc_polyblep_saw(float phase, float dt) {
    float v = 2.0f * phase - 1.0f;
    return v - poly_blep(phase, dt);
}

static inline float osc_polyblep_square(float phase, float dt, float pw) {
    float v = phase < pw ? 1.0f : -1.0f;
    v += poly_blep(phase, dt);
    float p2 = phase - pw;
    if (p2 < 0.0f) p2 += 1.0f;
    v -= poly_blep(p2, dt);
    return v;
}

static inline float osc_triangle(float phase) {
    float v = 4.0f * phase;
    if (phase < 0.25f) return v;
    if (phase < 0.75f) return 2.0f - v;
    return v - 4.0f;
}

/* Chamberlin State Variable Filter (2x oversampled for rock-solid stability up to Nyquist/3) */
static inline float svf_process_lp(ps_svf_t *svf, float input, float cutoff_hz, float reso_norm, float sr) {
    float fc = clampf(cutoff_hz, 35.0f, sr * 0.22f);
    float f = 2.0f * sinf((float)M_PI * fc / (sr * 2.0f));
    float q = clampf(1.0f - reso_norm * 0.88f, 0.12f, 1.0f);
    for (int i = 0; i < 2; ++i) {
        float high = input - svf->low - q * svf->band;
        svf->band += f * high;
        svf->low  += f * svf->band;
    }
    svf->low  = clampf(svf->low,  -4.0f, 4.0f);
    svf->band = clampf(svf->band, -4.0f, 4.0f);
    return svf->low;
}

static inline float svf_process_bp(ps_svf_t *svf, float input, float cutoff_hz, float reso_norm, float sr) {
    (void)svf_process_lp(svf, input, cutoff_hz, reso_norm, sr);
    return svf->band;
}

static void adsr_trigger(ps_adsr_t *env, const ps_track_patch_t *p, float sr) {
    float atk_s = 0.002f + powf(p->attack / 127.0f, 2.0f) * 0.60f;
    float dec_s = 0.015f + powf(p->decay / 127.0f, 2.0f) * 1.20f;
    float rel_s = 0.012f + powf(p->release / 127.0f, 2.0f) * 1.50f;
    env->attack_inc  = 1.0f / (atk_s * sr);
    env->decay_dec   = 1.0f / (dec_s * sr);
    env->sustain_lvl = clampf(p->sustain / 127.0f, 0.0f, 1.0f);
    env->release_dec = 1.0f / (rel_s * sr);
    env->stage = 1; /* Smoothly ramps from current level to 1.0 -> click-free retrigger */
}

static float adsr_tick(ps_adsr_t *env) {
    switch (env->stage) {
        case 1: /* Attack */
            env->level += env->attack_inc;
            if (env->level >= 1.0f) {
                env->level = 1.0f;
                env->stage = 2;
            }
            break;
        case 2: /* Decay */
            env->level -= env->decay_dec * (1.0f - env->sustain_lvl + 0.05f);
            if (env->level <= env->sustain_lvl) {
                env->level = env->sustain_lvl;
                env->stage = 3;
            }
            break;
        case 3: /* Sustain */
            env->level = env->sustain_lvl;
            break;
        case 4: /* Release */
            env->level -= env->release_dec * (env->level + 0.02f);
            if (env->level <= 0.0005f) {
                env->level = 0.0f;
                env->stage = 0;
            }
            break;
        default:
            env->level = 0.0f;
            break;
    }
    return env->level;
}

float ps_midi_note_to_hz(uint8_t note) {
    return 440.0f * powf(2.0f, ((float)note - 69.0f) / 12.0f);
}

static float cutoff_param_to_hz(uint8_t patch_cutoff, float macro_cutoff) {
    float norm = clampf((patch_cutoff / 127.0f) * (0.18f + 1.15f * macro_cutoff), 0.01f, 1.0f);
    return 60.0f * powf(180.0f, norm); /* ~60 Hz .. 10.8 kHz exponential sweep */
}

void ps_dsp_set_default_patches(ps_dsp_t *dsp) {
    /* Track 0: Drum Synth */
    dsp->patches[PS_TRACK_DRUM] = (ps_track_patch_t){
        .waveform = PS_WAVE_TRI, .level = 112, .pan = 64,
        .cutoff = 115, .reso = 18, .attack = 0, .decay = 48, .sustain = 0, .release = 32, .extra = 48, .muted = false
    };
    /* Track 1: 2-OP FM Bass */
    dsp->patches[PS_TRACK_FM_BASS] = (ps_track_patch_t){
        .waveform = PS_WAVE_FM, .level = 96, .pan = 64,
        .cutoff = 72, .reso = 36, .attack = 2, .decay = 52, .sustain = 48, .release = 28, .extra = 68, .muted = false
    };
    /* Track 2: PolyBLEP Saw/Square Lead */
    dsp->patches[PS_TRACK_LEAD] = (ps_track_patch_t){
        .waveform = PS_WAVE_SAW, .level = 78, .pan = 74,
        .cutoff = 88, .reso = 44, .attack = 4, .decay = 46, .sustain = 58, .release = 36, .extra = 32, .muted = false
    };
    /* Track 3: 4-Voice Warm Chord Pad/Stab */
    dsp->patches[PS_TRACK_CHORD] = (ps_track_patch_t){
        .waveform = PS_WAVE_SAW, .level = 70, .pan = 54,
        .cutoff = 68, .reso = 28, .attack = 16, .decay = 64, .sustain = 64, .release = 58, .extra = 48, .muted = false
    };
}

void ps_dsp_init(ps_dsp_t *dsp, uint32_t sample_rate) {
    memset(dsp, 0, sizeof(*dsp));
    dsp->sample_rate = sample_rate > 0 ? sample_rate : PS_SAMPLE_RATE;
    dsp->rng_state = 0x52C0FFEEu;
    dsp->master_cutoff = 0.72f;
    dsp->master_reso = 0.25f;
    dsp->master_volume = 0.85f;
    ps_dsp_set_default_patches(dsp);
}

void ps_dsp_set_macros(ps_dsp_t *dsp, float cutoff_norm, float reso_norm) {
    dsp->master_cutoff = clampf(cutoff_norm, 0.0f, 1.0f);
    dsp->master_reso   = clampf(reso_norm, 0.0f, 1.0f);
}

void ps_dsp_trigger_drum(ps_dsp_t *dsp, uint8_t note, uint8_t velocity) {
    int slot = 0;
    switch (note) {
        case 36: slot = 0; break; /* Kick */
        case 38: slot = 1; break; /* Snare */
        case 42: slot = 2; break; /* Closed Hi-Hat */
        case 46: slot = 3; break; /* Open Hi-Hat */
        case 39: slot = 4; break; /* Clap */
        default: slot = 5; break; /* Rimshot / Perc */
    }
    /* Choke open hat when closed hat triggers */
    if (slot == 2) {
        dsp->drums[3].env *= 0.15f;
    }
    ps_drum_voice_t *v = &dsp->drums[slot];
    v->active = true;
    v->drum_note = note;
    v->phase = 0.0f;
    v->phase2 = 0.0f;
    v->env = 1.0f;
    v->pitch_env = 1.0f;
    v->velocity = clampf(velocity / 127.0f, 0.05f, 1.0f);
    v->age_samples = 0;
    v->filter.low = 0.0f;
    v->filter.band = 0.0f;
}

void ps_dsp_trigger_fm_bass(ps_dsp_t *dsp, uint8_t note, uint8_t velocity, uint32_t gate_samples) {
    ps_fm_voice_t *v = &dsp->fm_bass;
    v->active = true;
    v->note = note;
    v->freq = ps_midi_note_to_hz(note);
    v->velocity = clampf(velocity / 127.0f, 0.05f, 1.0f);
    v->mod_env = 1.0f;
    v->gate_remaining = gate_samples;
    adsr_trigger(&v->adsr, &dsp->patches[PS_TRACK_FM_BASS], (float)dsp->sample_rate);
}

void ps_dsp_trigger_lead(ps_dsp_t *dsp, uint8_t note, uint8_t velocity, uint32_t gate_samples) {
    int chosen = 0;
    uint32_t oldest = 0xFFFFFFFFu;
    for (int i = 0; i < PS_LEAD_VOICES; ++i) {
        if (!dsp->lead[i].active) {
            chosen = i;
            break;
        }
        if (dsp->lead[i].age < oldest) {
            oldest = dsp->lead[i].age;
            chosen = i;
        }
    }
    ps_poly_voice_t *v = &dsp->lead[chosen];
    v->active = true;
    v->note = note;
    v->freq = ps_midi_note_to_hz(note);
    v->velocity = clampf(velocity / 127.0f, 0.05f, 1.0f);
    v->gate_remaining = gate_samples;
    v->age = ++dsp->voice_clock;
    v->pan_l = 0.72f;
    v->pan_r = 0.72f;
    adsr_trigger(&v->adsr, &dsp->patches[PS_TRACK_LEAD], (float)dsp->sample_rate);
}

void ps_dsp_trigger_chord(ps_dsp_t *dsp, uint8_t root_note, uint8_t chord_type, uint8_t velocity, uint32_t gate_samples) {
    static const int8_t intervals[6][4] = {
        {0, 4, 7, 11}, /* Maj7 */
        {0, 3, 7, 10}, /* Min7 */
        {0, 4, 7, 10}, /* Dom7 */
        {0, 5, 7, 12}, /* Sus4 */
        {0, 3, 7, 14}, /* Min9 */
        {0, 7, 12, 19} /* Power5 */
    };
    static const float spread_pan[4] = {-0.55f, -0.18f, 0.18f, 0.55f};
    uint8_t ct = chord_type < 6 ? chord_type : 0;
    float vel = clampf(velocity / 127.0f, 0.05f, 1.0f);
    float spread = dsp->patches[PS_TRACK_CHORD].extra / 127.0f;

    for (int i = 0; i < PS_CHORD_VOICES; ++i) {
        int n = (int)root_note + (int)intervals[ct][i];
        if (n < 24) n = 24;
        if (n > 108) n = 108;
        ps_poly_voice_t *v = &dsp->chord[i];
        v->active = true;
        v->note = (uint8_t)n;
        v->freq = ps_midi_note_to_hz((uint8_t)n);
        v->velocity = vel;
        v->gate_remaining = gate_samples;
        v->age = ++dsp->voice_clock;
        float p = spread_pan[i] * spread;
        v->pan_l = sqrtf(0.5f * (1.0f - p));
        v->pan_r = sqrtf(0.5f * (1.0f + p));
        adsr_trigger(&v->adsr, &dsp->patches[PS_TRACK_CHORD], (float)dsp->sample_rate);
    }
}

static float process_drum_sample(ps_dsp_t *dsp, float sr) {
    float sum = 0.0f;
    for (int i = 0; i < PS_DRUM_VOICES; ++i) {
        ps_drum_voice_t *v = &dsp->drums[i];
        if (!v->active) continue;
        v->age_samples++;
        float out = 0.0f;

        if (i == 0) { /* Analog Kick */
            float f = 48.0f + 135.0f * v->pitch_env * v->pitch_env;
            v->phase += f / sr;
            if (v->phase >= 1.0f) v->phase -= 1.0f;
            float click = (v->age_samples < 140) ? (sinf((float)v->age_samples * 0.45f) * (1.0f - v->age_samples / 140.0f) * 0.35f) : 0.0f;
            /* Soft 1.2ms fade-in prevents sample-0 pop */
            float ramp = v->age_samples < 52 ? (v->age_samples / 52.0f) : 1.0f;
            out = (sinf(2.0f * (float)M_PI * v->phase) + click) * v->env * ramp * 1.15f;
            v->pitch_env *= 0.9981f;
            v->env *= 0.99942f;
        } else if (i == 1) { /* Snare */
            v->phase += (185.0f + 60.0f * v->pitch_env) / sr;
            if (v->phase >= 1.0f) v->phase -= 1.0f;
            float body = osc_triangle(v->phase) * v->pitch_env * 0.65f;
            float nz = svf_process_bp(&v->filter, fast_noise(dsp), 2200.0f, 0.35f, sr);
            float ramp = v->age_samples < 32 ? (v->age_samples / 32.0f) : 1.0f;
            out = (body + nz * 0.95f) * v->env * ramp * 0.90f;
            v->pitch_env *= 0.9988f;
            v->env *= 0.99915f;
        } else if (i == 2 || i == 3) { /* Closed / Open Hi-Hat */
            v->phase += 3120.0f / sr;
            v->phase2 += 4870.0f / sr;
            if (v->phase >= 1.0f) v->phase -= 1.0f;
            if (v->phase2 >= 1.0f) v->phase2 -= 1.0f;
            float metal = ((v->phase < 0.5f) ^ (v->phase2 < 0.5f)) ? 0.5f : -0.5f;
            float raw = metal * 0.35f + fast_noise(dsp) * 0.65f;
            float hp = raw - svf_process_lp(&v->filter, raw, 5800.0f, 0.15f, sr);
            float ramp = v->age_samples < 24 ? (v->age_samples / 24.0f) : 1.0f;
            out = hp * v->env * ramp * 0.55f;
            v->env *= (i == 2) ? 0.9972f : 0.99945f;
        } else if (i == 4) { /* Hand Clap (3-burst envelope) */
            float burst = 1.0f;
            if (v->age_samples < 1400) {
                uint32_t sub = v->age_samples % 480;
                burst = 1.0f - (sub / 480.0f) * 0.7f;
            }
            float nz = svf_process_bp(&v->filter, fast_noise(dsp), 1400.0f, 0.55f, sr);
            float ramp = v->age_samples < 24 ? (v->age_samples / 24.0f) : 1.0f;
            out = nz * burst * v->env * ramp * 1.15f;
            v->env *= 0.99925f;
        } else { /* Rimshot */
            v->phase += 490.0f / sr;
            v->phase2 += 1680.0f / sr;
            if (v->phase >= 1.0f) v->phase -= 1.0f;
            if (v->phase2 >= 1.0f) v->phase2 -= 1.0f;
            float ramp = v->age_samples < 24 ? (v->age_samples / 24.0f) : 1.0f;
            out = (sinf(2.0f * (float)M_PI * v->phase) * 0.6f + sinf(2.0f * (float)M_PI * v->phase2) * 0.4f) * v->env * ramp * 0.85f;
            v->env *= 0.9975f;
        }

        sum += out * v->velocity;
        if (v->env < 0.0008f) {
            v->active = false;
        }
    }
    return sum;
}

void ps_dsp_render_f32(ps_dsp_t *dsp, float *out_left, float *out_right, uint32_t num_frames) {
    const float sr = (float)dsp->sample_rate;

    for (uint32_t n = 0; n < num_frames; ++n) {
        float mix_l = 0.0f;
        float mix_r = 0.0f;

        /* --- Track 0: Drum Synth --- */
        const ps_track_patch_t *p_drum = &dsp->patches[PS_TRACK_DRUM];
        float drum_s = process_drum_sample(dsp, sr);
        if (!p_drum->muted) {
            float g = (p_drum->level / 127.0f) * 0.58f;
            mix_l += drum_s * g;
            mix_r += drum_s * g;
        }

        /* --- Track 1: 2-OP FM Bass --- */
        const ps_track_patch_t *p_fm = &dsp->patches[PS_TRACK_FM_BASS];
        ps_fm_voice_t *fm = &dsp->fm_bass;
        if (fm->active) {
            if (fm->gate_remaining > 0) {
                fm->gate_remaining--;
                if (fm->gate_remaining == 0 && fm->adsr.stage != 4) {
                    fm->adsr.stage = 4;
                }
            }
            float env = adsr_tick(&fm->adsr);
            if (fm->adsr.stage == 0) {
                fm->active = false;
            } else {
                float ratio = 2.0f; /* Punchy 2:1 harmonic FM ratio */
                fm->carrier_phase += fm->freq / sr;
                fm->mod_phase += (fm->freq * ratio) / sr;
                if (fm->carrier_phase >= 1.0f) fm->carrier_phase -= 1.0f;
                if (fm->mod_phase >= 1.0f) fm->mod_phase -= 1.0f;

                float mod_idx = (0.3f + (p_fm->extra / 127.0f) * 3.2f) * fm->mod_env;
                fm->mod_env *= 0.9994f;
                float mod = sinf(2.0f * (float)M_PI * fm->mod_phase) * mod_idx;
                float raw = sinf(2.0f * (float)M_PI * fm->carrier_phase + mod);

                float fc = cutoff_param_to_hz(p_fm->cutoff, dsp->master_cutoff) * (0.45f + 0.95f * env);
                float res = clampf((p_fm->reso / 127.0f) * 0.6f + dsp->master_reso * 0.4f, 0.0f, 0.92f);
                float filt = svf_process_lp(&fm->filter, raw, fc, res, sr);
                if (!p_fm->muted) {
                    float g = (p_fm->level / 127.0f) * 0.42f * fm->velocity * env;
                    mix_l += filt * g;
                    mix_r += filt * g;
                }
            }
        }

        /* --- Track 2: 4-Voice PolyBLEP Lead --- */
        const ps_track_patch_t *p_lead = &dsp->patches[PS_TRACK_LEAD];
        float lead_gain = (p_lead->level / 127.0f) * 0.24f;
        float lead_detune = 1.0f + (p_lead->extra / 127.0f) * 0.008f;
        float lead_res = clampf((p_lead->reso / 127.0f) * 0.6f + dsp->master_reso * 0.4f, 0.0f, 0.90f);
        float lead_pan = (p_lead->pan - 64.0f) / 64.0f;
        float lead_pl = sqrtf(0.5f * (1.0f - lead_pan));
        float lead_pr = sqrtf(0.5f * (1.0f + lead_pan));

        for (int i = 0; i < PS_LEAD_VOICES; ++i) {
            ps_poly_voice_t *v = &dsp->lead[i];
            if (!v->active) continue;
            if (v->gate_remaining > 0) {
                v->gate_remaining--;
                if (v->gate_remaining == 0 && v->adsr.stage != 4) v->adsr.stage = 4;
            }
            float env = adsr_tick(&v->adsr);
            if (v->adsr.stage == 0) {
                v->active = false;
                continue;
            }
            float dt1 = v->freq / sr;
            float dt2 = (v->freq * lead_detune) / sr;
            v->phase += dt1;
            v->phase2 += dt2;
            if (v->phase >= 1.0f) v->phase -= 1.0f;
            if (v->phase2 >= 1.0f) v->phase2 -= 1.0f;

            float osc = 0.0f;
            if (p_lead->waveform == PS_WAVE_SQUARE) {
                osc = 0.6f * osc_polyblep_square(v->phase, dt1, 0.5f) + 0.4f * osc_polyblep_square(v->phase2, dt2, 0.35f);
            } else if (p_lead->waveform == PS_WAVE_TRI) {
                osc = osc_triangle(v->phase);
            } else {
                osc = 0.55f * osc_polyblep_saw(v->phase, dt1) + 0.45f * osc_polyblep_saw(v->phase2, dt2);
            }
            float fc = cutoff_param_to_hz(p_lead->cutoff, dsp->master_cutoff) * (0.35f + 1.15f * env);
            float filt = svf_process_lp(&v->filter, osc, fc, lead_res, sr);
            if (!p_lead->muted) {
                float s = filt * env * v->velocity * lead_gain;
                mix_l += s * lead_pl;
                mix_r += s * lead_pr;
            }
        }

        /* --- Track 3: 4-Voice Chord Engine --- */
        const ps_track_patch_t *p_ch = &dsp->patches[PS_TRACK_CHORD];
        float ch_gain = (p_ch->level / 127.0f) * 0.16f;
        float ch_res = clampf((p_ch->reso / 127.0f) * 0.55f + dsp->master_reso * 0.35f, 0.0f, 0.85f);
        for (int i = 0; i < PS_CHORD_VOICES; ++i) {
            ps_poly_voice_t *v = &dsp->chord[i];
            if (!v->active) continue;
            if (v->gate_remaining > 0) {
                v->gate_remaining--;
                if (v->gate_remaining == 0 && v->adsr.stage != 4) v->adsr.stage = 4;
            }
            float env = adsr_tick(&v->adsr);
            if (v->adsr.stage == 0) {
                v->active = false;
                continue;
            }
            float dt = v->freq / sr;
            v->phase += dt;
            if (v->phase >= 1.0f) v->phase -= 1.0f;
            float osc = 0.65f * osc_polyblep_saw(v->phase, dt) + 0.35f * osc_triangle(v->phase);
            float fc = cutoff_param_to_hz(p_ch->cutoff, dsp->master_cutoff) * (0.45f + 0.75f * env);
            float filt = svf_process_lp(&v->filter, osc, fc, ch_res, sr);
            if (!p_ch->muted) {
                float s = filt * env * v->velocity * ch_gain;
                mix_l += s * v->pan_l;
                mix_r += s * v->pan_r;
            }
        }

        /* --- Master DC Blocker (~15 Hz) + Smooth Soft-Clip Limiter --- */
        float dc_l = mix_l - dsp->dc_x_l + 0.9978f * dsp->dc_y_l;
        dsp->dc_x_l = mix_l;
        dsp->dc_y_l = dc_l;

        float dc_r = mix_r - dsp->dc_x_r + 0.9978f * dsp->dc_y_r;
        dsp->dc_x_r = mix_r;
        dsp->dc_y_r = dc_r;

        float out_l = tanhf(dc_l * dsp->master_volume * 1.15f) * 0.94f;
        float out_r = tanhf(dc_r * dsp->master_volume * 1.15f) * 0.94f;

        out_left[n] = out_l;
        out_right[n] = out_r;

        /* Decimated oscilloscope capture for 128x64 OLED */
        if ((n & 3u) == 0u) {
            dsp->scope_buf[dsp->scope_pos] = 0.5f * (out_l + out_r);
            dsp->scope_pos = (uint8_t)((dsp->scope_pos + 1u) & 127u);
        }
    }
}

void ps_dsp_render_i16(ps_dsp_t *dsp, int16_t *out_interleaved, uint32_t num_frames) {
    float left[256];
    float right[256];
    uint32_t done = 0;
    while (done < num_frames) {
        uint32_t chunk = num_frames - done;
        if (chunk > 256) chunk = 256;
        ps_dsp_render_f32(dsp, left, right, chunk);
        for (uint32_t i = 0; i < chunk; ++i) {
            float fl = clampf(left[i], -0.999f, 0.999f);
            float fr = clampf(right[i], -0.999f, 0.999f);
            out_interleaved[(done + i) * 2]     = (int16_t)lrintf(fl * 32767.0f);
            out_interleaved[(done + i) * 2 + 1] = (int16_t)lrintf(fr * 32767.0f);
        }
        done += chunk;
    }
}
