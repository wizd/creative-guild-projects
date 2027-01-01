/*
 * QuadMic USB — Host C11 Unit Test & 24-bit/48kHz WAV Verification Suite
 * Tests: 80 Hz HPF response, Vocal Compressor + Limiter zero-clipping,
 *        Clickless Tap-to-Mute smooth fade, Noise Gate, Dual-Capsule Polar Pattern,
 *        Gain Encoder Sync, USB CDC Protocol, and Real .wav Disk Read-Back Verification.
 *
 * MIT License — Copyright (c) 2026 Creative Guild Contributors
 */

#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "quadmic_dsp.h"
#include "quadmic_protocol.h"

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

static int g_tests_run = 0;
static int g_tests_failed = 0;

#define ASSERT_TRUE(cond, msg)                                                 \
    do {                                                                       \
        g_tests_run++;                                                         \
        if (!(cond)) {                                                         \
            g_tests_failed++;                                                  \
            fprintf(stderr, "  [FAIL] %s (line %d)\n", (msg), __LINE__);       \
        } else {                                                               \
            printf("  [PASS] %s\n", (msg));                                    \
        }                                                                      \
    } while (0)

static double measure_sine_gain_db(double freq_hz, bool hpf_enabled, float cutoff_hz) {
    quadmic_dsp_t dsp;
    quadmic_dsp_init(&dsp, 48000U);
    quadmic_dsp_set_hpf(&dsp, hpf_enabled, cutoff_hz);
    quadmic_dsp_set_gate(&dsp, false, -60.0f);
    quadmic_dsp_set_comp(&dsp, false, -18.0f, 3.0f, 0.0f);

    const size_t total = 48000U; /* 1.0 s */
    const size_t skip  = 16000U; /* settle transient */
    float *in  = (float *)malloc(total * sizeof(float));
    float *out = (float *)malloc(total * sizeof(float));
    if (!in || !out) exit(2);

    const double amp = 0.25;
    for (size_t i = 0; i < total; i++) {
        in[i] = (float)(amp * sin(2.0 * M_PI * freq_hz * (double)i / 48000.0));
    }
    quadmic_dsp_process_mono(&dsp, in, out, total);

    double in_sq = 0.0, out_sq = 0.0;
    for (size_t i = skip; i < total; i++) {
        in_sq  += (double)in[i] * (double)in[i];
        out_sq += (double)out[i] * (double)out[i];
    }
    free(in);
    free(out);
    return 10.0 * log10((out_sq + 1e-18) / (in_sq + 1e-18));
}

static void write_u16_le(FILE *f, uint16_t v) {
    uint8_t b[2] = {(uint8_t)(v & 0xFFU), (uint8_t)((v >> 8) & 0xFFU)};
    fwrite(b, 1, 2, f);
}

static void write_u32_le(FILE *f, uint32_t v) {
    uint8_t b[4] = {
        (uint8_t)(v & 0xFFU),
        (uint8_t)((v >> 8) & 0xFFU),
        (uint8_t)((v >> 16) & 0xFFU),
        (uint8_t)((v >> 24) & 0xFFU),
    };
    fwrite(b, 1, 4, f);
}

static bool write_wav_pcm24(const char *path, const float *ch_l, const float *ch_r, size_t frames, uint32_t sr) {
    FILE *f = fopen(path, "wb");
    if (!f) return false;
    uint16_t channels = ch_r ? 2U : 1U;
    uint16_t bps = 24U;
    uint16_t block_align = (uint16_t)(channels * (bps / 8U));
    uint32_t byte_rate = sr * (uint32_t)block_align;
    uint32_t data_bytes = (uint32_t)(frames * (size_t)block_align);

    fwrite("RIFF", 1, 4, f);
    write_u32_le(f, 36U + data_bytes);
    fwrite("WAVE", 1, 4, f);

    fwrite("fmt ", 1, 4, f);
    write_u32_le(f, 16U);
    write_u16_le(f, 1U); /* PCM */
    write_u16_le(f, channels);
    write_u32_le(f, sr);
    write_u32_le(f, byte_rate);
    write_u16_le(f, block_align);
    write_u16_le(f, bps);

    fwrite("data", 1, 4, f);
    write_u32_le(f, data_bytes);

    for (size_t i = 0; i < frames; i++) {
        int32_t sl = quadmic_float_to_pcm24(ch_l[i]);
        uint8_t bl[3] = {(uint8_t)(sl & 0xFF), (uint8_t)((sl >> 8) & 0xFF), (uint8_t)((sl >> 16) & 0xFF)};
        fwrite(bl, 1, 3, f);
        if (ch_r) {
            int32_t s_r = quadmic_float_to_pcm24(ch_r[i]);
            uint8_t br[3] = {(uint8_t)(s_r & 0xFF), (uint8_t)((s_r >> 8) & 0xFF), (uint8_t)((s_r >> 16) & 0xFF)};
            fwrite(br, 1, 3, f);
        }
    }
    fclose(f);
    return true;
}

typedef struct {
    bool     header_ok;
    uint32_t sample_rate;
    uint16_t channels;
    uint16_t bit_depth;
    size_t   frames;
    float    max_abs;
    uint32_t clipped_samples;
} wav_verify_t;

static wav_verify_t verify_wav_file(const char *path) {
    wav_verify_t res;
    memset(&res, 0, sizeof(res));
    FILE *f = fopen(path, "rb");
    if (!f) return res;
    uint8_t hdr[44];
    if (fread(hdr, 1, 44, f) != 44) {
        fclose(f);
        return res;
    }
    if (memcmp(hdr, "RIFF", 4) != 0 || memcmp(hdr + 8, "WAVE", 4) != 0 || memcmp(hdr + 36, "data", 4) != 0) {
        fclose(f);
        return res;
    }
    res.channels    = (uint16_t)(hdr[22] | (hdr[23] << 8));
    res.sample_rate = (uint32_t)(hdr[24] | (hdr[25] << 8) | (hdr[26] << 16) | (hdr[27] << 24));
    res.bit_depth   = (uint16_t)(hdr[34] | (hdr[35] << 8));
    uint32_t data_sz = (uint32_t)(hdr[40] | (hdr[41] << 8) | (hdr[42] << 16) | (hdr[43] << 24));
    res.header_ok   = (res.bit_depth == 24U && res.sample_rate == 48000U);
    size_t total_samples = data_sz / 3U;
    res.frames = (res.channels > 0) ? (total_samples / res.channels) : 0U;

    uint8_t b[3];
    for (size_t i = 0; i < total_samples; i++) {
        if (fread(b, 1, 3, f) != 3) break;
        int32_t v = (int32_t)((uint32_t)b[0] | ((uint32_t)b[1] << 8) | ((uint32_t)b[2] << 16));
        if (v & 0x800000) v |= ~0xFFFFFF;
        float fv = quadmic_pcm24_to_float(v);
        float a = fabsf(fv);
        if (a > res.max_abs) res.max_abs = a;
        if (v >= 8388606 || v <= -8388607) res.clipped_samples++;
    }
    fclose(f);
    return res;
}

int main(void) {
    printf("=== QuadMic USB C11 DSP & Protocol Verification Suite ===\n");

    /* 1. 80 Hz Butterworth High-Pass Filter response */
    printf("\n[Test 1] 80 Hz High-Pass Filter Frequency Response\n");
    double g20   = measure_sine_gain_db(20.0, true, 80.0f);
    double g40   = measure_sine_gain_db(40.0, true, 80.0f);
    double g80   = measure_sine_gain_db(80.0, true, 80.0f);
    double g250  = measure_sine_gain_db(250.0, true, 80.0f);
    double g1000 = measure_sine_gain_db(1000.0, true, 80.0f);
    double g10k  = measure_sine_gain_db(10000.0, true, 80.0f);
    printf("  Measured HPF curve: 20Hz=%.2fdB, 40Hz=%.2fdB, 80Hz=%.2fdB, 250Hz=%.2fdB, 1kHz=%.2fdB, 10kHz=%.2fdB\n",
           g20, g40, g80, g250, g1000, g10k);
    ASSERT_TRUE(g20 < -23.0, "20 Hz desk rumble attenuated by > 23 dB");
    ASSERT_TRUE(g40 < -11.5 && g40 > -13.5, "40 Hz sub-rumble attenuated ~12 dB");
    ASSERT_TRUE(fabs(g80 - (-3.01)) < 0.15, "80 Hz cutoff precisely -3.01 dB (+/-0.15 dB)");
    ASSERT_TRUE(fabs(g1000) < 0.05 && fabs(g10k) < 0.05, "1 kHz & 10 kHz vocal passband flat (+/-0.05 dB)");

    /* 2. Dynamic Compressor & Brickwall Limiter (Anti-Clipping on +12 dBFS shout) */
    printf("\n[Test 2] Soft-Knee Vocal Compressor + Brickwall Limiter Anti-Clipping\n");
    quadmic_dsp_t dsp_comp;
    quadmic_dsp_init(&dsp_comp, 48000U);
    quadmic_dsp_set_hpf(&dsp_comp, true, 80.0f);
    quadmic_dsp_set_gate(&dsp_comp, false, -60.0f);
    quadmic_dsp_set_comp(&dsp_comp, true, -18.0f, 3.0f, 4.0f);
    const size_t n_burst = 24000U;
    float *burst_in  = (float *)malloc(n_burst * sizeof(float));
    float *burst_out = (float *)malloc(n_burst * sizeof(float));
    for (size_t i = 0; i < n_burst; i++) {
        /* 4.0x linear (+12 dBFS overload shout/plosive) */
        burst_in[i] = (float)(4.0 * sin(2.0 * M_PI * 440.0 * (double)i / 48000.0));
    }
    quadmic_dsp_process_mono(&dsp_comp, burst_in, burst_out, n_burst);
    float max_burst = 0.0f;
    for (size_t i = 0; i < n_burst; i++) {
        if (fabsf(burst_out[i]) > max_burst) max_burst = fabsf(burst_out[i]);
    }
    float max_burst_db = 20.0f * log10f(max_burst + 1e-9f);
    printf("  +12.0 dBFS overload -> Peak=%.2f dBFS, GR=%.2f dB, clipped=%u\n",
           max_burst_db, dsp_comp.meter.gain_reduction_db, dsp_comp.meter.clipped_samples);
    ASSERT_TRUE(dsp_comp.meter.clipped_samples == 0U, "Zero clipped samples on +12 dBFS vocal shout");
    ASSERT_TRUE(max_burst_db <= -0.95f && max_burst_db >= -1.25f, "Peak controlled cleanly at -1.0 dBFS limiter ceiling");
    ASSERT_TRUE(dsp_comp.meter.gain_reduction_db > 10.0f, "Compressor + limiter engaged > 10 dB gain reduction");
    free(burst_in);
    free(burst_out);

    /* 3. Clickless Tap-to-Mute 15 ms Raised-Cosine Fade */
    printf("\n[Test 3] Clickless Tap-to-Mute Smooth Fade-Out & Fade-In\n");
    quadmic_dsp_t dsp_mute;
    quadmic_dsp_init(&dsp_mute, 48000U);
    quadmic_dsp_set_hpf(&dsp_mute, false, 80.0f);
    quadmic_dsp_set_gate(&dsp_mute, false, -60.0f);
    quadmic_dsp_set_comp(&dsp_mute, false, -18.0f, 3.0f, 0.0f);

    const size_t n_mute = 9600U; /* 200 ms */
    float *m_in  = (float *)malloc(n_mute * sizeof(float));
    float *m_out = (float *)malloc(n_mute * sizeof(float));
    const double tone_amp = 0.7;
    const double tone_hz  = 1000.0;
    for (size_t i = 0; i < n_mute; i++) {
        m_in[i] = (float)(tone_amp * sin(2.0 * M_PI * tone_hz * (double)i / 48000.0));
    }
    /* Process 0..40ms live, trigger mute at 40ms (1920), stay muted to 120ms (5760), unmute */
    quadmic_dsp_process_mono(&dsp_mute, m_in, m_out, 1920U);
    quadmic_dsp_set_mute(&dsp_mute, true);
    quadmic_dsp_process_mono(&dsp_mute, m_in + 1920U, m_out + 1920U, 3840U);
    quadmic_dsp_set_mute(&dsp_mute, false);
    quadmic_dsp_process_mono(&dsp_mute, m_in + 5760U, m_out + 5760U, n_mute - 5760U);

    /* Theoretical max step of 1 kHz 0.7-amp sine at 48kHz = 0.7 * 2*pi*1000/48000 = 0.09163 */
    float max_step_all = 0.0f;
    float max_muted_floor = 0.0f;
    for (size_t i = 1; i < n_mute; i++) {
        float diff = fabsf(m_out[i] - m_out[i - 1]);
        if (diff > max_step_all) max_step_all = diff;
        /* Between 65ms (3120) and 115ms (5520), must be absolute digital silence */
        if (i >= 3120U && i < 5520U) {
            if (fabsf(m_out[i]) > max_muted_floor) max_muted_floor = fabsf(m_out[i]);
        }
    }
    float tail_peak = 0.0f;
    for (size_t i = 7200U; i < n_mute; i++) {
        if (fabsf(m_out[i]) > tail_peak) tail_peak = fabsf(m_out[i]);
    }
    printf("  Max sample step=%.5f (sine nominal 0.09163), muted floor=%.7f, post-unmute peak=%.4f\n",
           max_step_all, max_muted_floor, tail_peak);
    ASSERT_TRUE(max_step_all < 0.098f, "Zero click/pop discontinuity across mute and unmute ramps");
    ASSERT_TRUE(max_muted_floor == 0.0f, "Absolute 0.000000 digital silence while muted");
    ASSERT_TRUE(fabsf(tail_peak - 0.7f) < 0.01f, "Full amplitude cleanly restored after unmute");
    free(m_in);
    free(m_out);

    /* 4. Noise Gate & Dual-Capsule Polar Pattern & Gain Encoder Sync */
    printf("\n[Test 4] Noise Gate, Cardioid/Omni Beamformer & Gain Knob Sync\n");
    quadmic_dsp_t dsp_misc;
    quadmic_dsp_init(&dsp_misc, 48000U);
    quadmic_dsp_set_comp(&dsp_misc, false, -18.0f, 3.0f, 0.0f);
    quadmic_dsp_set_gate(&dsp_misc, true, -45.0f);
    float quiet[9600], quiet_out[9600];
    for (size_t i = 0; i < 9600U; i++) {
        quiet[i] = 0.001f * sinf((float)(2.0 * M_PI * 500.0 * (double)i / 48000.0)); /* -60 dBFS noise */
    }
    /* Run 3 blocks (600 ms) so 60ms hold + 120ms smooth release settle completely */
    for (int b = 0; b < 3; b++) {
        quadmic_dsp_process_mono(&dsp_misc, quiet, quiet_out, 9600U);
    }
    printf("  Noise gate on -60 dBFS floor: open=%d, steady out_rms=%.2f dBFS\n",
           dsp_misc.meter.gate_open ? 1 : 0, dsp_misc.meter.out_rms_dbfs);
    ASSERT_TRUE(!dsp_misc.meter.gate_open && dsp_misc.meter.out_rms_dbfs < -85.0f,
                "Noise gate closes smoothly on -60 dBFS ambient floor");

    /* Cardioid vs Omni check on dual capsule */
    quadmic_dsp_init(&dsp_misc, 48000U);
    quadmic_dsp_set_gate(&dsp_misc, false, -60.0f);
    quadmic_dsp_set_comp(&dsp_misc, false, -18.0f, 3.0f, 0.0f);
    float fch[4800], rch[4800], out_card[4800], out_omni[4800];
    /* Rear-arriving sound: rear capsule leads front capsule by 1 sample */
    for (size_t i = 0; i < 4800U; i++) {
        rch[i] = 0.5f * sinf((float)(2.0 * M_PI * 1000.0 * (double)i / 48000.0));
        fch[i] = (i > 0) ? rch[i - 1] : 0.0f;
    }
    quadmic_dsp_set_polar(&dsp_misc, QUADMIC_POLAR_CARDIOID);
    quadmic_dsp_process_dual_capsule(&dsp_misc, fch, rch, out_card, 4800U);
    float rms_card = dsp_misc.meter.out_rms_dbfs;
    quadmic_dsp_set_polar(&dsp_misc, QUADMIC_POLAR_OMNI);
    quadmic_dsp_process_dual_capsule(&dsp_misc, fch, rch, out_omni, 4800U);
    float rms_omni = dsp_misc.meter.out_rms_dbfs;
    printf("  Rear keyboard source: Cardioid=%.2f dBFS vs Omni=%.2f dBFS (rejection=%.2f dB)\n",
           rms_card, rms_omni, rms_omni - rms_card);
    ASSERT_TRUE((rms_omni - rms_card) > 9.0f, "Cardioid polar mode rejects rear sound by > 9 dB vs Omni");

    /* Gain encoder sync & clamping */
    quadmic_dsp_set_gain_db(&dsp_misc, 0.0f);
    float g1 = quadmic_dsp_encoder_step(&dsp_misc, 10);  /* +5.0 dB */
    float g2 = quadmic_dsp_encoder_step(&dsp_misc, 200); /* clamp +36.0 dB */
    float g3 = quadmic_dsp_encoder_step(&dsp_misc, -200); /* clamp -12.0 dB */
    ASSERT_TRUE(fabsf(g1 - 5.0f) < 1e-4f && fabsf(g2 - 36.0f) < 1e-4f && fabsf(g3 - (-12.0f)) < 1e-4f,
                "Gain knob quadrature sync steps 0.5 dB and clamps [-12, +36] dB");

    /* 5. USB CDC JSON Control Protocol */
    printf("\n[Test 5] USB CDC Control Protocol Codec & Safety\n");
    quadmic_dsp_t dsp_p;
    quadmic_device_ui_t ui_p;
    quadmic_dsp_init(&dsp_p, 48000U);
    quadmic_ui_init_defaults(&ui_p);
    char resp[512];
    bool ok_set = quadmic_protocol_handle_line(
        "{\"cmd\":\"set\",\"hpf\":1,\"hpf_hz\":120,\"comp\":1,\"comp_thresh\":-20,\"gain_db\":9.5,\"polar\":\"omni\",\"rgb\":\"#ffe4b5\",\"mute\":1}",
        &dsp_p, &ui_p, resp, sizeof(resp));
    ASSERT_TRUE(ok_set && dsp_p.hpf.cutoff_hz == 120.0f && fabsf(dsp_p.gain.target_db - 9.5f) < 1e-3f &&
                dsp_p.polar_mode == QUADMIC_POLAR_OMNI && ui_p.rgb_r == 0xFF && ui_p.rgb_g == 0xE4 &&
                ui_p.rgb_b == 0xB5 && dsp_p.mute.muted,
                "Protocol SET updates HPF, Comp, Gain, Polar, RGB Ring & Mute accurately");
    bool bad_cmd = quadmic_protocol_handle_line("{malformed_garbage!!!}", &dsp_p, &ui_p, resp, sizeof(resp));
    ASSERT_TRUE(!bad_cmd && strstr(resp, "\"type\":\"err\"") != NULL,
                "Protocol rejects malformed input safely without crash");

    /* 6. End-to-End 24-bit 48 kHz Real .wav Generation & Read-Back Verification */
    printf("\n[Test 6] Real 24-bit 48 kHz Studio Vocal .wav Generation & Zero-Clip Audit\n");
    quadmic_dsp_t dsp_wav;
    quadmic_dsp_init(&dsp_wav, 48000U);
    quadmic_dsp_set_hpf(&dsp_wav, true, 80.0f);
    quadmic_dsp_set_gate(&dsp_wav, true, -50.0f);
    quadmic_dsp_set_comp(&dsp_wav, true, -18.0f, 3.0f, 4.0f);

    const size_t wav_frames = 48000U * 4U; /* 4.0 seconds @ 48 kHz */
    float *raw_sig  = (float *)malloc(wav_frames * sizeof(float));
    float *proc_sig = (float *)malloc(wav_frames * sizeof(float));
    for (size_t i = 0; i < wav_frames; i++) {
        double t = (double)i / 48000.0;
        /* Desk bump rumble (32 Hz) + synthetic multi-formant studio vocal + plosive burst at t=1.5..1.8s */
        double rumble = 0.28 * sin(2.0 * M_PI * 32.0 * t);
        double cadence = (t < 0.3 || (t > 2.2 && t < 3.0)) ? 0.0 : (0.5 + 0.5 * sin(2.0 * M_PI * 3.5 * t));
        double f0 = 145.0 + 18.0 * sin(2.0 * M_PI * 2.1 * t);
        double vocal = cadence * (0.35 * sin(2.0 * M_PI * f0 * t)
                                + 0.25 * sin(2.0 * M_PI * f0 * 3.0 * t)
                                + 0.14 * sin(2.0 * M_PI * f0 * 6.0 * t));
        double plosive = (t >= 1.50 && t <= 1.75) ? (2.4 * sin(2.0 * M_PI * 220.0 * t)) : 0.0;
        raw_sig[i] = (float)(rumble + vocal + plosive);
    }

    /* Process in realistic 96-sample (2 ms) DMA blocks; tap mute at t=2.40s, unmute at t=2.95s */
    for (size_t pos = 0; pos < wav_frames; pos += 96U) {
        if (pos == 48000U * 2U + 19200U) quadmic_dsp_set_mute(&dsp_wav, true);
        if (pos == 48000U * 2U + 45600U) quadmic_dsp_set_mute(&dsp_wav, false);
        size_t chunk = (wav_frames - pos >= 96U) ? 96U : (wav_frames - pos);
        quadmic_dsp_process_mono(&dsp_wav, raw_sig + pos, proc_sig + pos, chunk);
    }

    /* Clamp raw copy only when writing comparison L channel so raw clipping is audibly obvious */
    float *raw_for_wav = (float *)malloc(wav_frames * sizeof(float));
    for (size_t i = 0; i < wav_frames; i++) {
        float v = raw_sig[i];
        if (v > 0.9999f) v = 0.9999f;
        if (v < -0.9999f) v = -0.9999f;
        raw_for_wav[i] = v;
    }

    bool w1 = write_wav_pcm24("out/quadmic_dsp_verified_48k24b.wav", proc_sig, NULL, wav_frames, 48000U);
    bool w2 = write_wav_pcm24("out/quadmic_dsp_ab_compare_stereo_48k24b.wav", raw_for_wav, proc_sig, wav_frames, 48000U);
    ASSERT_TRUE(w1 && w2, "Wrote 24-bit 48 kHz mono verified WAV & stereo A/B comparison WAV");

    wav_verify_t v_mono = verify_wav_file("out/quadmic_dsp_verified_48k24b.wav");
    float wav_peak_db = 20.0f * log10f(v_mono.max_abs + 1e-9f);
    printf("  WAV read-back: %u Hz, %u-bit, %u ch, %zu frames, peak=%.2f dBFS, clipped=%u\n",
           v_mono.sample_rate, v_mono.bit_depth, v_mono.channels, v_mono.frames, wav_peak_db, v_mono.clipped_samples);
    ASSERT_TRUE(v_mono.header_ok && v_mono.frames == wav_frames && v_mono.channels == 1U,
                "WAV RIFF/PCM24 header & frame count verified on disk");
    ASSERT_TRUE(v_mono.clipped_samples == 0U && wav_peak_db <= -0.95f,
                "Verified WAV has 0 clipped samples and peak <= -0.95 dBFS");

    /* Write machine-readable JSON verification metrics */
    FILE *jf = fopen("out/dsp_verification_metrics.json", "w");
    if (jf) {
        fprintf(jf,
            "{\n"
            "  \"sample_rate_hz\": 48000,\n"
            "  \"bit_depth\": 24,\n"
            "  \"hpf_80hz_response_db\": {\"20Hz\": %.2f, \"40Hz\": %.2f, \"80Hz\": %.2f, \"250Hz\": %.2f, \"1000Hz\": %.2f, \"10000Hz\": %.2f},\n"
            "  \"compressor_overload_test\": {\"input_dbfs\": 12.0, \"output_peak_dbfs\": %.2f, \"gain_reduction_db\": %.2f, \"clipped_samples\": %u},\n"
            "  \"clickless_mute_test\": {\"ramp_ms\": 15.0, \"max_sample_step\": %.5f, \"muted_floor\": %.7f},\n"
            "  \"cardioid_rear_rejection_db\": %.2f,\n"
            "  \"verified_wav\": {\"file\": \"quadmic_dsp_verified_48k24b.wav\", \"frames\": %zu, \"peak_dbfs\": %.2f, \"clipped_samples\": %u},\n"
            "  \"tests_run\": %d,\n"
            "  \"tests_failed\": %d\n"
            "}\n",
            g20, g40, g80, g250, g1000, g10k,
            max_burst_db, dsp_comp.meter.gain_reduction_db, dsp_comp.meter.clipped_samples,
            max_step_all, max_muted_floor,
            rms_omni - rms_card,
            v_mono.frames, wav_peak_db, v_mono.clipped_samples,
            g_tests_run, g_tests_failed
        );
        fclose(jf);
    }

    free(raw_sig);
    free(proc_sig);
    free(raw_for_wav);

    printf("\n=== Summary: %d/%d assertions passed ===\n", g_tests_run - g_tests_failed, g_tests_run);
    return (g_tests_failed == 0) ? 0 : 1;
}
