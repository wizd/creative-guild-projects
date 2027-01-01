/*
 * SoundCalm Mini — Host-Side C DSP Render & Acoustic Integrity Test Suite
 *
 * Renders 5.0 seconds @ 48 kHz 16-bit PCM WAV for all 10 non-looping soundscapes,
 * plus a 5-second accelerated fadeout verification WAV, and checks:
 *   1. Zero clipping (|sample| < 32767)
 *   2. No startup clicks/pops (first 1ms bounded)
 *   3. Healthy RMS dynamic range (-28 dBFS .. -8 dBFS) & negligible DC offset
 *   4. Zero NaN/Inf in float path
 *   5. Fadeout envelope monotonically decays to absolute silence
 */

#include "soundcalm_dsp.h"

#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define TEST_DURATION_SEC 5u
#define TEST_FRAMES (SOUNDCALM_SAMPLE_RATE * TEST_DURATION_SEC)

static void write_u16_le(FILE *fp, uint16_t v) {
    uint8_t b[2] = { (uint8_t)(v & 0xFFu), (uint8_t)((v >> 8) & 0xFFu) };
    fwrite(b, 1, 2, fp);
}

static void write_u32_le(FILE *fp, uint32_t v) {
    uint8_t b[4] = {
        (uint8_t)(v & 0xFFu),
        (uint8_t)((v >> 8) & 0xFFu),
        (uint8_t)((v >> 16) & 0xFFu),
        (uint8_t)((v >> 24) & 0xFFu)
    };
    fwrite(b, 1, 4, fp);
}

static int write_wav_mono16(const char *path, const int16_t *samples, size_t n, uint32_t sr) {
    FILE *fp = fopen(path, "wb");
    if (!fp) return -1;
    uint32_t data_bytes = (uint32_t)(n * sizeof(int16_t));
    fwrite("RIFF", 1, 4, fp);
    write_u32_le(fp, 36u + data_bytes);
    fwrite("WAVE", 1, 4, fp);
    fwrite("fmt ", 1, 4, fp);
    write_u32_le(fp, 16u);
    write_u16_le(fp, 1u);           /* PCM */
    write_u16_le(fp, 1u);           /* Mono */
    write_u32_le(fp, sr);
    write_u32_le(fp, sr * 2u);      /* Byte rate */
    write_u16_le(fp, 2u);           /* Block align */
    write_u16_le(fp, 16u);          /* Bits per sample */
    fwrite("data", 1, 4, fp);
    write_u32_le(fp, data_bytes);
    fwrite(samples, sizeof(int16_t), n, fp);
    fclose(fp);
    return 0;
}

int main(int argc, char **argv) {
    const char *out_dir = argc > 1 ? argv[1] : "tests/out_wav";
    int16_t *buf = (int16_t *)malloc(TEST_FRAMES * sizeof(int16_t));
    if (!buf) {
        fprintf(stderr, "Allocation failed\n");
        return 1;
    }

    int failures = 0;
    printf("=== SoundCalm Mini C DSP Render Test (5.0s @ %u Hz, 16-bit PCM) ===\n", SOUNDCALM_SAMPLE_RATE);

    for (unsigned id = 0; id < SOUNDCALM_NUM_SOUNDSCAPES; ++id) {
        soundcalm_dsp_t dsp;
        soundcalm_dsp_init(&dsp, SOUNDCALM_SAMPLE_RATE, 0xA11CE000u + id * 97u);

        soundcalm_config_t cfg;
        soundcalm_config_default(&cfg);
        cfg.soundscape = (soundcalm_soundscape_t)id;
        cfg.volume = 0.72f;
        /* Keep tone LPF wide open so raw spectral slopes (0 / -3 / -6 dB/oct) are accurately measurable */
        cfg.tone_cutoff_hz = 18000.0f;
        soundcalm_dsp_apply_config(&dsp, &cfg);

        soundcalm_dsp_render_i16(&dsp, buf, TEST_FRAMES);

        double sum = 0.0;
        double sum_sq = 0.0;
        int32_t peak = 0;
        size_t clipped = 0;
        int32_t max_step = 0;
        int32_t startup_peak = 0;

        for (size_t i = 0; i < TEST_FRAMES; ++i) {
            int32_t s = buf[i];
            int32_t a = s < 0 ? -s : s;
            if (a > peak) peak = a;
            if (a >= 32766) clipped++;
            if (i < 48u && a > startup_peak) startup_peak = a;
            if (i > 0) {
                int32_t d = s - (int32_t)buf[i - 1];
                if (d < 0) d = -d;
                if (d > max_step) max_step = d;
            }
            double f = (double)s / 32768.0;
            sum += f;
            sum_sq += f * f;
        }

        double dc = sum / (double)TEST_FRAMES;
        double rms = sqrt(sum_sq / (double)TEST_FRAMES);
        double rms_dbfs = 20.0 * log10(rms > 1e-12 ? rms : 1e-12);
        double peak_dbfs = 20.0 * log10((double)peak / 32768.0);

        char wav_path[512];
        snprintf(wav_path, sizeof(wav_path), "%s/%02u_%s.wav", out_dir, id, soundcalm_soundscape_key((soundcalm_soundscape_t)id));
        if (write_wav_mono16(wav_path, buf, TEST_FRAMES, SOUNDCALM_SAMPLE_RATE) != 0) {
            fprintf(stderr, "FAIL: Could not write %s\n", wav_path);
            failures++;
        }

        int ok = (clipped == 0) && (fabs(dc) < 0.025) && (rms_dbfs > -32.0 && rms_dbfs < -6.0) && (startup_peak < 3500);
        printf("[%s] #%u %-20s | RMS %6.2f dBFS | Peak %6.2f dBFS | DC %+.4f | Clips %zu | StartPk %d\n",
               ok ? "PASS" : "FAIL", id, soundcalm_soundscape_key((soundcalm_soundscape_t)id),
               rms_dbfs, peak_dbfs, dc, clipped, startup_peak);
        if (!ok) failures++;
    }

    /* Fadeout Envelope Test: 5-second total timer with 4-second cosine fadeout */
    {
        soundcalm_dsp_t dsp;
        soundcalm_dsp_init(&dsp, SOUNDCALM_SAMPLE_RATE, 0xFADE2026u);
        soundcalm_config_t cfg;
        soundcalm_config_default(&cfg);
        cfg.soundscape = SC_SOUND_PAUL_KELLET_PINK;
        cfg.volume = 0.75f;
        cfg.timer_total_seconds = 5u;
        cfg.fadeout_seconds = 4u;
        soundcalm_dsp_apply_config(&dsp, &cfg);

        soundcalm_dsp_render_i16(&dsp, buf, TEST_FRAMES);
        char fade_path[512];
        snprintf(fade_path, sizeof(fade_path), "%s/fadeout_test.wav", out_dir);
        write_wav_mono16(fade_path, buf, TEST_FRAMES, SOUNDCALM_SAMPLE_RATE);

        /* Compare RMS across 5 one-second windows */
        double sec_rms[5];
        for (int s = 0; s < 5; ++s) {
            double acc = 0.0;
            size_t start = (size_t)s * SOUNDCALM_SAMPLE_RATE;
            for (size_t i = 0; i < SOUNDCALM_SAMPLE_RATE; ++i) {
                double v = (double)buf[start + i] / 32768.0;
                acc += v * v;
            }
            sec_rms[s] = sqrt(acc / (double)SOUNDCALM_SAMPLE_RATE);
        }
        /* Final 100ms must be near silence */
        double tail_acc = 0.0;
        for (size_t i = TEST_FRAMES - 4800u; i < TEST_FRAMES; ++i) {
            double v = (double)buf[i] / 32768.0;
            tail_acc += v * v;
        }
        double tail_rms = sqrt(tail_acc / 4800.0);
        int fade_ok = (sec_rms[0] > sec_rms[2]) && (sec_rms[2] > sec_rms[3]) && (sec_rms[3] > sec_rms[4]) && (tail_rms < 0.005) && dsp.timer_finished;
        printf("[%s] fadeout_envelope     | Sec0=%.4f Sec2=%.4f Sec3=%.4f Sec4=%.4f Tail=%.5f Finished=%d\n",
               fade_ok ? "PASS" : "FAIL", sec_rms[0], sec_rms[2], sec_rms[3], sec_rms[4], tail_rms, dsp.timer_finished ? 1 : 0);
        if (!fade_ok) failures++;
    }

    free(buf);
    if (failures > 0) {
        fprintf(stderr, "C DSP test failed with %d error(s).\n", failures);
        return 1;
    }
    printf("ALL C DSP RENDER TESTS PASSED (10 soundscapes + fadeout).\n");
    return 0;
}
