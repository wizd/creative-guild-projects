#ifndef POCKETSYNTH_SYSEX_PATCH_H
#define POCKETSYNTH_SYSEX_PATCH_H

#include "dsp_engine.h"
#include "sequencer.h"
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/*
 * PocketSynth MIDI SysEx (.syx) Wire Protocol v1
 * Frame (exact 310 bytes, 100% 7-bit MIDI compliant):
 *   [0..5]   : F0 7D 50 53 01 01  (SysEx, Non-Commercial ID, "PS", Ver 1, Cmd FullDump)
 *   [6..11]  : Global (bpm_x10_hi, bpm_x10_lo, swing_pct, master_cutoff, master_reso, master_vol)
 *   [12..51] : 4x Track Patch (10 bytes each: wave, level, pan, cutoff, reso, atk, dec, sus, rel, extra)
 *   [52..307]: 4x16 Steps (4 bytes each: flags[active|accent|chord<<2], note, velocity, gate_7)
 *   [308]    : XOR checksum of bytes [6..307] & 0x7F
 *   [309]    : F7 (End of SysEx)
 */
#define PS_SYSEX_DUMP_SIZE 310

typedef enum {
    PS_SYSEX_OK           = 0,
    PS_SYSEX_ERR_LENGTH   = -1,
    PS_SYSEX_ERR_HEADER   = -2,
    PS_SYSEX_ERR_7BIT     = -3,
    PS_SYSEX_ERR_CHECKSUM = -4,
} ps_sysex_err_t;

size_t         ps_sysex_encode_dump(const ps_sequencer_t *seq, const ps_dsp_t *dsp, uint8_t out_buf[PS_SYSEX_DUMP_SIZE]);
ps_sysex_err_t ps_sysex_decode_dump(const uint8_t *buf, size_t len, ps_sequencer_t *seq, ps_dsp_t *dsp);

#ifdef __cplusplus
}
#endif

#endif /* POCKETSYNTH_SYSEX_PATCH_H */
