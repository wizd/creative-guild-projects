#include "sysex_patch.h"

#include <math.h>

static inline uint8_t clamp7(int v) {
    if (v < 0) return 0;
    if (v > 127) return 127;
    return (uint8_t)v;
}

size_t ps_sysex_encode_dump(const ps_sequencer_t *seq, const ps_dsp_t *dsp, uint8_t out_buf[PS_SYSEX_DUMP_SIZE]) {
    size_t p = 0;
    out_buf[p++] = 0xF0;
    out_buf[p++] = 0x7D; /* Non-commercial / Educational SysEx ID */
    out_buf[p++] = 0x50; /* 'P' */
    out_buf[p++] = 0x53; /* 'S' */
    out_buf[p++] = 0x01; /* Protocol version 1 */
    out_buf[p++] = 0x01; /* Command: Full Pattern + Patch Dump */

    /* Global block (6 bytes) */
    int bpm_x10 = (int)lrintf(seq->pattern.bpm * 10.0f);
    if (bpm_x10 < 600) bpm_x10 = 600;
    if (bpm_x10 > 2000) bpm_x10 = 2000;
    out_buf[p++] = (uint8_t)((bpm_x10 >> 7) & 0x7F);
    out_buf[p++] = (uint8_t)(bpm_x10 & 0x7F);
    out_buf[p++] = clamp7(seq->pattern.swing_pct);
    out_buf[p++] = clamp7((int)lrintf(dsp->master_cutoff * 127.0f));
    out_buf[p++] = clamp7((int)lrintf(dsp->master_reso * 127.0f));
    out_buf[p++] = clamp7((int)lrintf(dsp->master_volume * 127.0f));

    /* 4x Track Patches (40 bytes) */
    for (int t = 0; t < PS_NUM_TRACKS; ++t) {
        const ps_track_patch_t *pt = &dsp->patches[t];
        out_buf[p++] = (uint8_t)((pt->waveform & 0x03) | (pt->muted ? 0x40 : 0x00));
        out_buf[p++] = clamp7(pt->level);
        out_buf[p++] = clamp7(pt->pan);
        out_buf[p++] = clamp7(pt->cutoff);
        out_buf[p++] = clamp7(pt->reso);
        out_buf[p++] = clamp7(pt->attack);
        out_buf[p++] = clamp7(pt->decay);
        out_buf[p++] = clamp7(pt->sustain);
        out_buf[p++] = clamp7(pt->release);
        out_buf[p++] = clamp7(pt->extra);
    }

    /* 4x16 Steps (256 bytes) */
    for (int t = 0; t < PS_NUM_TRACKS; ++t) {
        for (int s = 0; s < PS_NUM_STEPS; ++s) {
            const ps_step_t *st = &seq->pattern.steps[t][s];
            uint8_t flags = (uint8_t)((st->active ? 0x01 : 0x00)
                                    | (st->accent ? 0x02 : 0x00)
                                    | ((st->chord_type & 0x07) << 2));
            out_buf[p++] = flags & 0x7F;
            out_buf[p++] = clamp7(st->note);
            out_buf[p++] = clamp7(st->velocity);
            out_buf[p++] = clamp7(st->gate_7);
        }
    }

    uint8_t xsum = 0;
    for (size_t i = 6; i < 308; ++i) {
        xsum ^= out_buf[i];
    }
    out_buf[p++] = xsum & 0x7F;
    out_buf[p++] = 0xF7;
    return p;
}

ps_sysex_err_t ps_sysex_decode_dump(const uint8_t *buf, size_t len, ps_sequencer_t *seq, ps_dsp_t *dsp) {
    if (len != PS_SYSEX_DUMP_SIZE) return PS_SYSEX_ERR_LENGTH;
    if (buf[0] != 0xF0 || buf[1] != 0x7D || buf[2] != 0x50 || buf[3] != 0x53 ||
        buf[4] != 0x01 || buf[5] != 0x01 || buf[PS_SYSEX_DUMP_SIZE - 1] != 0xF7) {
        return PS_SYSEX_ERR_HEADER;
    }

    uint8_t xsum = 0;
    for (size_t i = 6; i < 308; ++i) {
        if (buf[i] & 0x80) return PS_SYSEX_ERR_7BIT;
        xsum ^= buf[i];
    }
    if ((xsum & 0x7F) != buf[308]) {
        return PS_SYSEX_ERR_CHECKSUM;
    }

    size_t p = 6;
    int bpm_x10 = ((int)buf[p] << 7) | (int)buf[p + 1];
    p += 2;
    ps_seq_set_bpm(seq, bpm_x10 / 10.0f);
    ps_seq_set_swing(seq, buf[p++]);
    dsp->master_cutoff = buf[p++] / 127.0f;
    dsp->master_reso   = buf[p++] / 127.0f;
    dsp->master_volume = buf[p++] / 127.0f;

    for (int t = 0; t < PS_NUM_TRACKS; ++t) {
        ps_track_patch_t *pt = &dsp->patches[t];
        uint8_t wm = buf[p++];
        pt->waveform = wm & 0x03;
        pt->muted    = (wm & 0x40) != 0;
        pt->level    = buf[p++];
        pt->pan      = buf[p++];
        pt->cutoff   = buf[p++];
        pt->reso     = buf[p++];
        pt->attack   = buf[p++];
        pt->decay    = buf[p++];
        pt->sustain  = buf[p++];
        pt->release  = buf[p++];
        pt->extra    = buf[p++];
    }

    for (int t = 0; t < PS_NUM_TRACKS; ++t) {
        for (int s = 0; s < PS_NUM_STEPS; ++s) {
            ps_step_t *st = &seq->pattern.steps[t][s];
            uint8_t flags  = buf[p++];
            st->active     = (flags & 0x01) != 0;
            st->accent     = (flags & 0x02) != 0;
            st->chord_type = (flags >> 2) & 0x07;
            if (st->chord_type > 5) st->chord_type = 0;
            st->note       = buf[p++];
            st->velocity   = buf[p++];
            st->gate_7     = buf[p++];
        }
    }
    return PS_SYSEX_OK;
}
