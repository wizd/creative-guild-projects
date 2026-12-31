#include "dsp_engine.h"
#include "oled_ui.h"
#include "sequencer.h"
#include "sysex_patch.h"

#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int g_passed = 0;
static int g_failed = 0;

#define ASSERT_TRUE(name, cond) do { \
    if (cond) { g_passed++; printf("[PASS] %s\n", name); } \
    else { g_failed++; fprintf(stderr, "[FAIL] %s (line %d)\n", name, __LINE__); } \
} while (0)

static double compute_rms(const float *buf, uint32_t n) {
    double sum = 0.0;
    for (uint32_t i = 0; i < n; ++i) sum += (double)buf[i] * (double)buf[i];
    return sqrt(sum / (double)n);
}

static bool has_nan_or_inf(const float *buf, uint32_t n) {
    for (uint32_t i = 0; i < n; ++i) {
        if (isnan(buf[i]) || isinf(buf[i])) return true;
    }
    return false;
}

static double hf_energy_proxy(const float *buf, uint32_t n) {
    double sum = 0.0;
    for (uint32_t i = 1; i < n; ++i) {
        double d = (double)buf[i] - (double)buf[i - 1];
        sum += d * d;
    }
    return sqrt(sum / (double)(n - 1));
}

int main(int argc, char **argv) {
    const char *wav_path = argc > 1 ? argv[1] : "pocketsynth_demo.wav";
    const char *report_path = argc > 2 ? argv[2] : "test_report.json";

    /* 1. MIDI Pitch Conversion */
    ASSERT_TRUE("midi_to_hz_A4", fabsf(ps_midi_note_to_hz(69) - 440.0f) < 0.01f);
    ASSERT_TRUE("midi_to_hz_C4", fabsf(ps_midi_note_to_hz(60) - 261.6256f) < 0.05f);
    ASSERT_TRUE("midi_to_hz_A2", fabsf(ps_midi_note_to_hz(45) - 110.0f) < 0.01f);

    /* 2. All 6 Drum Voices Render Cleanly */
    const uint8_t drum_notes[6] = {36, 38, 42, 46, 39, 37};
    bool all_drums_ok = true;
    for (int d = 0; d < 6; ++d) {
        ps_dsp_t dsp;
        ps_dsp_init(&dsp, PS_SAMPLE_RATE);
        ps_dsp_trigger_drum(&dsp, drum_notes[d], 115);
        float l[4096], r[4096];
        ps_dsp_render_f32(&dsp, l, r, 4096);
        double rms = compute_rms(l, 4096);
        if (has_nan_or_inf(l, 4096) || rms < 0.005 || rms > 0.95) all_drums_ok = false;
    }
    ASSERT_TRUE("drum_6_voices_clean_synthesis", all_drums_ok);

    /* 3. 2-OP FM Bass + SVF Low-Pass Filter Cutoff Response (FM Bass & Sawtooth) */
    {
        ps_dsp_t d_low, d_high;
        ps_dsp_init(&d_low, PS_SAMPLE_RATE);
        ps_dsp_init(&d_high, PS_SAMPLE_RATE);
        d_low.patches[PS_TRACK_FM_BASS].extra = 110;
        d_high.patches[PS_TRACK_FM_BASS].extra = 110;
        ps_dsp_set_macros(&d_low, 0.05f, 0.15f);
        ps_dsp_set_macros(&d_high, 0.95f, 0.15f);
        ps_dsp_trigger_fm_bass(&d_low, 50, 120, 4096);
        ps_dsp_trigger_fm_bass(&d_high, 50, 120, 4096);
        float l1[2048], r1[2048], l2[2048], r2[2048];
        ps_dsp_render_f32(&d_low, l1, r1, 2048);
        ps_dsp_render_f32(&d_high, l2, r2, 2048);
        double hf_lo = hf_energy_proxy(l1, 1024);
        double hf_hi = hf_energy_proxy(l2, 1024);
        ASSERT_TRUE("fm_bass_svf_filter_attenuates_highs", !has_nan_or_inf(l1, 2048) && !has_nan_or_inf(l2, 2048) && hf_hi > hf_lo * 1.4);

        /* Bright PolyBLEP sawtooth cutoff sweep test (>3x HF attenuation when closed) */
        ps_dsp_init(&d_low, PS_SAMPLE_RATE);
        ps_dsp_init(&d_high, PS_SAMPLE_RATE);
        ps_dsp_set_macros(&d_low, 0.05f, 0.10f);
        ps_dsp_set_macros(&d_high, 0.95f, 0.10f);
        ps_dsp_trigger_lead(&d_low, 69, 120, 4096);
        ps_dsp_trigger_lead(&d_high, 69, 120, 4096);
        ps_dsp_render_f32(&d_low, l1, r1, 2048);
        ps_dsp_render_f32(&d_high, l2, r2, 2048);
        ASSERT_TRUE("lead_saw_svf_lpf_strong_rolloff", hf_energy_proxy(l2, 2048) > hf_energy_proxy(l1, 2048) * 3.0);
    }

    /* 4. 4-Voice PolyBLEP Lead (Saw + Square + Voice Stealing) */
    {
        ps_dsp_t dsp;
        ps_dsp_init(&dsp, PS_SAMPLE_RATE);
        dsp.patches[PS_TRACK_LEAD].waveform = PS_WAVE_SQUARE;
        for (int k = 0; k < 6; ++k) {
            ps_dsp_trigger_lead(&dsp, (uint8_t)(60 + k * 2), 100, 4096);
        }
        float l[4096], r[4096];
        ps_dsp_render_f32(&dsp, l, r, 4096);
        ASSERT_TRUE("poly_lead_4voice_stealing_and_square", !has_nan_or_inf(l, 4096) && compute_rms(l, 4096) > 0.02);
    }

    /* 5. 4-Voice Chord Engine with Stereo Spread */
    {
        ps_dsp_t dsp;
        ps_dsp_init(&dsp, PS_SAMPLE_RATE);
        dsp.patches[PS_TRACK_CHORD].extra = 120; /* wide stereo spread */
        ps_dsp_trigger_chord(&dsp, 50, PS_CHORD_MIN7, 100, 8192);
        float l[4096], r[4096];
        ps_dsp_render_f32(&dsp, l, r, 4096);
        double diff = 0.0;
        for (int i = 0; i < 4096; ++i) diff += fabs((double)l[i] - (double)r[i]);
        ASSERT_TRUE("chord_4voice_stereo_spread", !has_nan_or_inf(l, 4096) && compute_rms(l, 4096) > 0.02 && diff > 5.0);
    }

    /* 6. Sequencer BPM Clamping (60..200) & Swing Timing Conservation */
    {
        ps_sequencer_t seq;
        ps_seq_init(&seq);
        ps_seq_set_bpm(&seq, 25.0f);
        bool clamp_lo = (seq.pattern.bpm == 60.0f);
        ps_seq_set_bpm(&seq, 320.0f);
        bool clamp_hi = (seq.pattern.bpm == 200.0f);
        ps_seq_set_bpm(&seq, 120.0f);
        ps_seq_set_swing(&seq, 50);
        double even_d = ps_seq_step_duration_samples(&seq, 0, PS_SAMPLE_RATE);
        double odd_d  = ps_seq_step_duration_samples(&seq, 1, PS_SAMPLE_RATE);
        double nominal_pair = ((60.0 / 120.0) * 0.5) * PS_SAMPLE_RATE;
        ASSERT_TRUE("sequencer_bpm_clamp_60_200", clamp_lo && clamp_hi);
        ASSERT_TRUE("sequencer_swing_conserves_pair_tempo", even_d > odd_d && fabs((even_d + odd_d) - nominal_pair) < 1e-6);
    }

    /* 7. SysEx Encode/Decode Round-trip & Error Rejection */
    {
        ps_dsp_t d1, d2;
        ps_sequencer_t s1, s2;
        ps_dsp_init(&d1, PS_SAMPLE_RATE);
        ps_dsp_init(&d2, PS_SAMPLE_RATE);
        ps_seq_load_demo_pattern(&s1);
        ps_seq_init(&s2);

        uint8_t buf[PS_SYSEX_DUMP_SIZE];
        size_t len = ps_sysex_encode_dump(&s1, &d1, buf);
        bool all_7bit = true;
        for (size_t i = 1; i + 1 < len; ++i) {
            if (buf[i] & 0x80) all_7bit = false;
        }
        ps_sysex_err_t rc = ps_sysex_decode_dump(buf, len, &s2, &d2);
        bool match = (len == PS_SYSEX_DUMP_SIZE) && all_7bit && (rc == PS_SYSEX_OK) &&
                     (fabsf(s1.pattern.bpm - s2.pattern.bpm) < 0.15f) &&
                     (s1.pattern.swing_pct == s2.pattern.swing_pct) &&
                     (s1.pattern.steps[3][4].note == s2.pattern.steps[3][4].note) &&
                     (s1.pattern.steps[3][4].chord_type == s2.pattern.steps[3][4].chord_type);
        ASSERT_TRUE("sysex_roundtrip_310b_7bit_safe", match);

        buf[20] ^= 0x01; /* Corrupt payload byte */
        ASSERT_TRUE("sysex_rejects_bad_checksum", ps_sysex_decode_dump(buf, len, &s2, &d2) == PS_SYSEX_ERR_CHECKSUM);
    }

    /* 8. OLED 128x64 Framebuffer Rendering */
    {
        ps_dsp_t dsp;
        ps_sequencer_t seq;
        ps_oled_fb_t oled;
        ps_dsp_init(&dsp, PS_SAMPLE_RATE);
        ps_seq_load_demo_pattern(&seq);
        ps_seq_start(&seq);
        int16_t tmp[512];
        ps_seq_process_i16(&seq, &dsp, tmp, 256);
        ps_oled_render_frame(&oled, &seq, &dsp, 0);
        int lit_bits = 0;
        for (int i = 0; i < PS_OLED_FB_BYTES; ++i) {
            uint8_t b = oled.fb[i];
            while (b) { lit_bits += (b & 1); b >>= 1; }
        }
        ASSERT_TRUE("oled_128x64_framebuffer_renders", lit_bits > 200 && lit_bits < 4000);
    }

    /* 9. Real Rendered Demo WAV Quality Audit (No Clipping, Low DC Offset, No Pops/Clicks) */
    double peak_norm = 0.0, rms_dbfs = -120.0, peak_dbfs = -120.0, dc_offset = 0.0, max_delta = 0.0;
    uint32_t clipped_samples = 0;
    uint32_t wav_frames = 0;
    FILE *fw = fopen(wav_path, "rb");
    ASSERT_TRUE("demo_wav_exists", fw != NULL);
    if (fw) {
        uint8_t hdr[44];
        size_t hr = fread(hdr, 1, 44, fw);
        uint32_t data_bytes = (uint32_t)hdr[40] | ((uint32_t)hdr[41] << 8) | ((uint32_t)hdr[42] << 16) | ((uint32_t)hdr[43] << 24);
        wav_frames = data_bytes / 4;
        int16_t *pcm = (int16_t *)malloc(data_bytes);
        size_t dr = fread(pcm, 1, data_bytes, fw);
        fclose(fw);

        double sum_sq = 0.0, sum_dc_l = 0.0, sum_dc_r = 0.0;
        float prev_l = 0.0f, prev_r = 0.0f;
        for (uint32_t i = 0; i < wav_frames; ++i) {
            int16_t sl = pcm[i * 2];
            int16_t sr = pcm[i * 2 + 1];
            if (sl == 32767 || sl <= -32767 || sr == 32767 || sr <= -32767) clipped_samples++;
            float fl = (float)sl / 32768.0f;
            float fr = (float)sr / 32768.0f;
            double a = fabs((double)fl);
            double b = fabs((double)fr);
            if (a > peak_norm) peak_norm = a;
            if (b > peak_norm) peak_norm = b;
            sum_sq += 0.5 * ((double)fl * fl + (double)fr * fr);
            sum_dc_l += fl;
            sum_dc_r += fr;
            if (i > 0) {
                double dl = fabs((double)fl - (double)prev_l);
                double dr2 = fabs((double)fr - (double)prev_r);
                if (dl > max_delta) max_delta = dl;
                if (dr2 > max_delta) max_delta = dr2;
            }
            prev_l = fl;
            prev_r = fr;
        }
        free(pcm);

        double rms = sqrt(sum_sq / (double)(wav_frames > 0 ? wav_frames : 1));
        rms_dbfs = 20.0 * log10(rms + 1e-12);
        peak_dbfs = 20.0 * log10(peak_norm + 1e-12);
        dc_offset = fmax(fabs(sum_dc_l / wav_frames), fabs(sum_dc_r / wav_frames));

        ASSERT_TRUE("wav_header_valid_and_complete", hr == 44 && dr == data_bytes && wav_frames > 300000);
        ASSERT_TRUE("wav_zero_digital_clipping", clipped_samples == 0 && peak_norm < 0.99);
        ASSERT_TRUE("wav_healthy_musical_loudness", rms_dbfs > -22.0 && rms_dbfs < -6.0);
        ASSERT_TRUE("wav_low_dc_offset", dc_offset < 0.003);
        ASSERT_TRUE("wav_no_pop_or_click_spikes", max_delta < 0.45);
    }

    FILE *fr = fopen(report_path, "w");
    if (fr) {
        fprintf(fr,
            "{\n"
            "  \"suite\": \"pocketsynth_host_dsp_tests\",\n"
            "  \"passed\": %d,\n"
            "  \"failed\": %d,\n"
            "  \"wav_metrics\": {\n"
            "    \"file\": \"%s\",\n"
            "    \"sample_rate_hz\": %d,\n"
            "    \"channels\": 2,\n"
            "    \"bit_depth\": 16,\n"
            "    \"frames\": %u,\n"
            "    \"duration_sec\": %.3f,\n"
            "    \"peak_norm\": %.5f,\n"
            "    \"peak_dbfs\": %.2f,\n"
            "    \"rms_dbfs\": %.2f,\n"
            "    \"dc_offset\": %.6f,\n"
            "    \"max_sample_delta\": %.5f,\n"
            "    \"clipped_samples\": %u\n"
            "  }\n"
            "}\n",
            g_passed, g_failed, wav_path, PS_SAMPLE_RATE, wav_frames,
            (double)wav_frames / PS_SAMPLE_RATE, peak_norm, peak_dbfs, rms_dbfs,
            dc_offset, max_delta, clipped_samples
        );
        fclose(fr);
    }

    printf("\nSummary: %d passed, %d failed | WAV peak=%.2f dBFS, RMS=%.2f dBFS, DC=%.6f, max_delta=%.4f, clipped=%u\n",
           g_passed, g_failed, peak_dbfs, rms_dbfs, dc_offset, max_delta, clipped_samples);
    return g_failed == 0 ? 0 : 1;
}
