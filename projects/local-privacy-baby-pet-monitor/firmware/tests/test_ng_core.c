#include "ng_audio_dsp.h"
#include "ng_env_monitor.h"
#include "ng_lan_auth.h"

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

static int g_passed = 0;
static int g_failed = 0;

#define EXPECT_TRUE(cond, msg) do { \
    if (cond) { \
        g_passed++; \
    } else { \
        fprintf(stderr, "FAIL [%s:%d]: %s\n", __FILE__, __LINE__, msg); \
        g_failed++; \
    } \
} while (0)

static void test_lan_ipv4_filter(void) {
    EXPECT_TRUE(ng_is_lan_ipv4_str("192.168.1.42"), "192.168.x.x allowed");
    EXPECT_TRUE(ng_is_lan_ipv4_str("10.0.0.15"), "10.x.x.x allowed");
    EXPECT_TRUE(ng_is_lan_ipv4_str("172.16.0.1"), "172.16.0.1 allowed");
    EXPECT_TRUE(ng_is_lan_ipv4_str("172.31.255.254"), "172.31.255.254 allowed");
    EXPECT_TRUE(ng_is_lan_ipv4_str("127.0.0.1"), "127.0.0.1 loopback allowed");
    EXPECT_TRUE(ng_is_lan_ipv4_str("169.254.10.2"), "169.254 link-local allowed");

    /* Strictly block public internet IPs & malformed strings */
    EXPECT_TRUE(!ng_is_lan_ipv4_str("8.8.8.8"), "8.8.8.8 blocked");
    EXPECT_TRUE(!ng_is_lan_ipv4_str("1.1.1.1"), "1.1.1.1 blocked");
    EXPECT_TRUE(!ng_is_lan_ipv4_str("172.15.255.255"), "172.15.x blocked");
    EXPECT_TRUE(!ng_is_lan_ipv4_str("172.32.0.1"), "172.32.x blocked");
    EXPECT_TRUE(!ng_is_lan_ipv4_str("192.169.1.1"), "192.169.x blocked");
    EXPECT_TRUE(!ng_is_lan_ipv4_str("999.1.1.1"), "invalid octet blocked");
    EXPECT_TRUE(!ng_is_lan_ipv4_str("192.168.1.1abc"), "trailing garbage blocked");
}

static void test_hmac_sha256_and_tokens(void) {
    /* RFC 4231 Test Case 2: key="Jefe", data="what do ya want for nothing?" */
    const uint8_t key[] = "Jefe";
    const uint8_t msg[] = "what do ya want for nothing?";
    const uint8_t expected[32] = {
        0x5b, 0xdc, 0xc1, 0x46, 0xbf, 0x60, 0x75, 0x4e,
        0x6a, 0x04, 0x24, 0x26, 0x08, 0x95, 0x75, 0xc7,
        0x5a, 0x00, 0x3f, 0x08, 0x9d, 0x27, 0x39, 0x83,
        0x9d, 0xec, 0x58, 0xb9, 0x64, 0xec, 0x38, 0x43
    };
    uint8_t mac[32];
    ng_hmac_sha256(key, 4, msg, 28, mac);
    EXPECT_TRUE(ng_ct_equal(mac, expected, 32), "HMAC-SHA256 matches RFC 4231 vector #2");

    /* Token issue, verify, expiry, and tamper rejection */
    const uint8_t test_ephemeral_secret[16] = {1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16};
    char token[NG_TOKEN_MAX_LEN];
    EXPECT_TRUE(ng_token_issue(test_ephemeral_secret, 16, 1700003600ULL, token, sizeof(token)), "issue token");
    EXPECT_TRUE(ng_token_verify(test_ephemeral_secret, 16, token, 1700000000ULL), "valid token accepted");
    EXPECT_TRUE(!ng_token_verify(test_ephemeral_secret, 16, token, 1700004000ULL), "expired token rejected");

    token[strlen(token) - 1] = (token[strlen(token) - 1] == 'a') ? 'b' : 'a';
    EXPECT_TRUE(!ng_token_verify(test_ephemeral_secret, 16, token, 1700000000ULL), "tampered token rejected");

    /* Brute-force PIN lockout guard */
    ng_auth_guard_t guard;
    ng_auth_guard_init(&guard);
    for (unsigned i = 0; i < NG_AUTH_MAX_FAILURES; ++i) {
        EXPECT_TRUE(!ng_auth_guard_check_pin(&guard, "4829", "0000", 1000 + i), "wrong PIN rejected");
    }
    EXPECT_TRUE(!ng_auth_guard_check_pin(&guard, "4829", "4829", 1050), "locked out even with right PIN");
    EXPECT_TRUE(ng_auth_guard_check_pin(&guard, "4829", "4829", 1400), "accepted after lockout expiry");
}

static void test_audio_dsp_cry_bark_and_noise_rejection(void) {
    ng_audio_detector_t det;
    ng_audio_metrics_t metrics;
    int16_t pcm[NG_AUDIO_FRAME_SAMPLES];

    /* 1. Silence must produce NG_AUDIO_EVENT_NONE */
    ng_audio_detector_init(&det);
    memset(pcm, 0, sizeof(pcm));
    for (int f = 0; f < 25; ++f) {
        EXPECT_TRUE(
            ng_audio_detector_process(&det, pcm, NG_AUDIO_FRAME_SAMPLES, &metrics) == NG_AUDIO_EVENT_NONE,
            "silence produces no alert"
        );
    }

    /* 2. Sustained baby cry (450Hz fundamental + 1050Hz + 1500Hz harmonics) must trigger CRY */
    ng_audio_detector_init(&det);
    bool cry_triggered = false;
    for (int f = 0; f < 20; ++f) {
        for (size_t i = 0; i < NG_AUDIO_FRAME_SAMPLES; ++i) {
            float t = (float)(f * NG_AUDIO_FRAME_SAMPLES + (int)i) / (float)NG_AUDIO_SAMPLE_RATE_HZ;
            float s = 0.25f * sinf(2.0f * (float)M_PI * 440.0f * t)
                    + 0.18f * sinf(2.0f * (float)M_PI * 1050.0f * t)
                    + 0.12f * sinf(2.0f * (float)M_PI * 1450.0f * t);
            pcm[i] = (int16_t)(s * 32767.0f);
        }
        if (ng_audio_detector_process(&det, pcm, NG_AUDIO_FRAME_SAMPLES, &metrics) == NG_AUDIO_EVENT_CRY) {
            cry_triggered = true;
            break;
        }
    }
    EXPECT_TRUE(cry_triggered, "sustained harmonic baby cry triggers NG_AUDIO_EVENT_CRY");
    EXPECT_TRUE(metrics.cry_spectral_ratio >= 0.58f, "cry spectral ratio >= 0.58");

    /* 3. Sharp impulsive double dog bark must trigger BARK */
    ng_audio_detector_init(&det);
    bool bark_triggered = false;
    for (int f = 0; f < 20; ++f) {
        memset(pcm, 0, sizeof(pcm));
        if (f == 2 || f == 10) {
            /* Short 4ms high-crest burst inside 32ms window */
            for (size_t i = 100; i < 164; ++i) {
                float t = (float)(i - 100) / (float)NG_AUDIO_SAMPLE_RATE_HZ;
                float env = expf(-120.0f * t);
                float s = 0.85f * env * (sinf(2.0f * (float)M_PI * 550.0f * t) + 0.5f * sinf(2.0f * (float)M_PI * 1100.0f * t)) * 0.65f;
                pcm[i] = (int16_t)(s * 32767.0f);
            }
        }
        if (ng_audio_detector_process(&det, pcm, NG_AUDIO_FRAME_SAMPLES, &metrics) == NG_AUDIO_EVENT_BARK) {
            bark_triggered = true;
            break;
        }
    }
    EXPECT_TRUE(bark_triggered, "double impulsive dog bark triggers NG_AUDIO_EVENT_BARK");

    /* 4. Broadband steady white noise must NOT false-trigger CRY or BARK */
    ng_audio_detector_init(&det);
    uint32_t rng = 1234567u;
    bool false_alarm = false;
    for (int f = 0; f < 30; ++f) {
        for (size_t i = 0; i < NG_AUDIO_FRAME_SAMPLES; ++i) {
            rng = rng * 1664525u + 1013904223u;
            float w = ((float)((int32_t)(rng >> 16) - 32768)) / 32768.0f;
            pcm[i] = (int16_t)(w * 0.14f * 32767.0f);
        }
        ng_audio_event_t ev = ng_audio_detector_process(&det, pcm, NG_AUDIO_FRAME_SAMPLES, &metrics);
        if (ev == NG_AUDIO_EVENT_CRY || ev == NG_AUDIO_EVENT_BARK) {
            false_alarm = true;
        }
    }
    EXPECT_TRUE(!false_alarm, "steady broadband white noise does not false-trigger cry/bark");

    /* 5. Built-in lullaby & pink-noise PCM synthesizer stays within safe amplitude bounds */
    ng_lullaby_synth_t synth;
    ng_lullaby_synth_init(&synth, NG_TRACK_LULLABY_TWINKLE, 1.0f);
    ng_lullaby_synth_fill(&synth, pcm, NG_AUDIO_FRAME_SAMPLES);
    int16_t max_abs = 0;
    for (size_t i = 0; i < NG_AUDIO_FRAME_SAMPLES; ++i) {
        int16_t a = (pcm[i] < 0) ? (int16_t)(-pcm[i]) : pcm[i];
        if (a > max_abs) max_abs = a;
    }
    EXPECT_TRUE(max_abs > 1000 && max_abs <= 19000, "lullaby synth audible and nursery-SPL capped");
}

static void test_sht40_and_privacy_interlock(void) {
    /* Sensirion SHT40 CRC-8 check: datasheet example 0xBE 0xEF -> CRC 0x92 */
    const uint8_t vec[2] = {0xBE, 0xEF};
    EXPECT_TRUE(ng_sht40_crc8(vec, 2) == 0x92, "SHT40 CRC-8 matches Sensirion datasheet vector");

    /* Construct valid frame for ~23.0°C (t_ticks=25468) and ~50.0%RH (rh_ticks=29360) */
    uint8_t raw[6] = {0x63, 0x7C, 0x00, 0x72, 0xB0, 0x00};
    raw[2] = ng_sht40_crc8(raw, 2);
    raw[5] = ng_sht40_crc8(raw + 3, 2);
    float temp_c = 0.0f, rh = 0.0f;
    EXPECT_TRUE(ng_sht40_decode(raw, &temp_c, &rh), "SHT40 valid frame decodes");
    EXPECT_TRUE(fabsf(temp_c - 23.0f) < 0.1f && fabsf(rh - 50.0f) < 0.2f, "SHT40 temp & RH accurate");

    raw[2] ^= 0xFF; /* Corrupt CRC */
    EXPECT_TRUE(!ng_sht40_decode(raw, &temp_c, &rh), "SHT40 corrupted CRC rejected");

    /* Nursery environment hysteresis */
    ng_env_monitor_t mon;
    ng_env_monitor_init(&mon);
    EXPECT_TRUE(ng_env_monitor_update(&mon, 22.5f, 48.0f) == NG_ENV_OK, "comfort range OK");
    EXPECT_TRUE((ng_env_monitor_update(&mon, 27.2f, 48.0f) & NG_ENV_TEMP_HIGH) != 0, "high temp triggers");
    EXPECT_TRUE((ng_env_monitor_update(&mon, 25.8f, 48.0f) & NG_ENV_TEMP_HIGH) != 0, "hysteresis holds high temp at 25.8C");
    EXPECT_TRUE(ng_env_monitor_update(&mon, 25.2f, 48.0f) == NG_ENV_OK, "clears below hysteresis 25.5C");

    /* Physical privacy shutter interlock */
    ng_privacy_input_t pin = {
        .shutter_closed = true,
        .ir_safety_jumper_closed = true,
        .ir_mode = NG_IR_MODE_ON,
        .ambient_lux = 1.0f,
        .prev_ir_active = true
    };
    ng_privacy_output_t pout = ng_privacy_eval(&pin);
    EXPECT_TRUE(pout.video_blanked && !pout.ir_active && pout.ir_pwm_duty == 0, "shutter closed forces video blank & IR OFF");
    EXPECT_TRUE(pout.audio_active, "audio stays independent of lens shutter per Phase 1 spec");

    /* Open shutter with safety jumper OPEN -> IR must still stay OFF */
    pin.shutter_closed = false;
    pin.ir_safety_jumper_closed = false;
    pout = ng_privacy_eval(&pin);
    EXPECT_TRUE(!pout.video_blanked && !pout.ir_active, "IR disabled when JP_IR_EN safety jumper is open");

    /* Open shutter + safety jumper CLOSED + dark room -> IR turns ON with safe PWM cap */
    pin.ir_safety_jumper_closed = true;
    pin.ir_mode = NG_IR_MODE_AUTO;
    pin.ambient_lux = 3.0f;
    pin.prev_ir_active = false;
    pout = ng_privacy_eval(&pin);
    EXPECT_TRUE(pout.ir_active && pout.ir_pwm_duty == 140, "IR auto activates in dark room when jumper closed");
}

int main(void) {
    test_lan_ipv4_filter();
    test_hmac_sha256_and_tokens();
    test_audio_dsp_cry_bark_and_noise_rejection();
    test_sht40_and_privacy_interlock();

    printf("ng_core unit tests: %d passed, %d failed\n", g_passed, g_failed);
    return (g_failed == 0) ? 0 : 1;
}
