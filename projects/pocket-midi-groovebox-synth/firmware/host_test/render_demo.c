#include "dsp_engine.h"
#include "sequencer.h"
#include "sysex_patch.h"

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static void write_u16_le(FILE *f, uint16_t v) {
    uint8_t b[2] = { (uint8_t)(v & 0xFF), (uint8_t)((v >> 8) & 0xFF) };
    fwrite(b, 1, 2, f);
}

static void write_u32_le(FILE *f, uint32_t v) {
    uint8_t b[4] = {
        (uint8_t)(v & 0xFF),
        (uint8_t)((v >> 8) & 0xFF),
        (uint8_t)((v >> 16) & 0xFF),
        (uint8_t)((v >> 24) & 0xFF)
    };
    fwrite(b, 1, 4, f);
}

int main(int argc, char **argv) {
    const char *wav_path = argc > 1 ? argv[1] : "pocketsynth_demo.wav";
    const char *syx_path = argc > 2 ? argv[2] : "reference_demo.syx";

    ps_dsp_t dsp;
    ps_sequencer_t seq;
    ps_dsp_init(&dsp, PS_SAMPLE_RATE);
    ps_seq_load_demo_pattern(&seq);

    /* Export reference SysEx dump for cross-language verification with Web Patch Studio */
    uint8_t syx[PS_SYSEX_DUMP_SIZE];
    size_t syx_len = ps_sysex_encode_dump(&seq, &dsp, syx);
    FILE *fs = fopen(syx_path, "wb");
    if (!fs) {
        fprintf(stderr, "Failed to open %s\n", syx_path);
        return 1;
    }
    fwrite(syx, 1, syx_len, fs);
    fclose(fs);

    /* Render 4 bars (64 sixteenth-note steps) at 124 BPM + 0.5s release tail */
    double bar_sec = (60.0 / (double)seq.pattern.bpm) * 4.0;
    uint32_t total_frames = (uint32_t)((bar_sec * 4.0 + 0.5) * (double)PS_SAMPLE_RATE);
    int16_t *pcm = (int16_t *)calloc((size_t)total_frames * 2, sizeof(int16_t));
    if (!pcm) {
        fprintf(stderr, "Out of memory\n");
        return 1;
    }

    ps_seq_start(&seq);
    uint32_t pos = 0;
    uint32_t play_frames = (uint32_t)(bar_sec * 4.0 * (double)PS_SAMPLE_RATE);
    while (pos < total_frames) {
        uint32_t chunk = 256;
        if (pos + chunk > total_frames) chunk = total_frames - pos;
        if (pos >= play_frames && seq.playing) {
            ps_seq_stop(&seq);
        }
        /* Gentle real-time filter cutoff sweep across the 4 bars (simulating RV1 knob turn!) */
        float progress = (float)pos / (float)play_frames;
        if (progress > 1.0f) progress = 1.0f;
        float cutoff_sweep = 0.42f + 0.48f * progress;
        ps_dsp_set_macros(&dsp, cutoff_sweep, 0.30f);

        ps_seq_process_i16(&seq, &dsp, &pcm[pos * 2], chunk);
        pos += chunk;
    }

    FILE *fw = fopen(wav_path, "wb");
    if (!fw) {
        fprintf(stderr, "Failed to open %s\n", wav_path);
        free(pcm);
        return 1;
    }
    uint32_t data_bytes = total_frames * 2 * sizeof(int16_t);
    fwrite("RIFF", 1, 4, fw);
    write_u32_le(fw, 36 + data_bytes);
    fwrite("WAVE", 1, 4, fw);
    fwrite("fmt ", 1, 4, fw);
    write_u32_le(fw, 16);            /* PCM chunk size */
    write_u16_le(fw, 1);             /* PCM format */
    write_u16_le(fw, 2);             /* Stereo */
    write_u32_le(fw, PS_SAMPLE_RATE);
    write_u32_le(fw, PS_SAMPLE_RATE * 2 * sizeof(int16_t));
    write_u16_le(fw, 2 * sizeof(int16_t));
    write_u16_le(fw, 16);            /* Bits per sample */
    fwrite("data", 1, 4, fw);
    write_u32_le(fw, data_bytes);
    fwrite(pcm, 1, data_bytes, fw);
    fclose(fw);
    free(pcm);

    printf("Rendered %u stereo frames (%.2fs @ %dHz) -> %s (and %zu-byte %s)\n",
           total_frames, (double)total_frames / PS_SAMPLE_RATE, PS_SAMPLE_RATE, wav_path, syx_len, syx_path);
    return 0;
}
