#include "band_tuner.h"
#include "channel_store.h"
#include "goertzel_1050hz.h"
#include "power_manager.h"
#include "radio_scanner.h"
#include "sos_beacon.h"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

static int g_passed = 0;
static int g_failed = 0;

#define ASSERT_TRUE(cond)                                                                      \
    do {                                                                                       \
        if (!(cond)) {                                                                         \
            std::fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);               \
            g_failed++;                                                                        \
            return;                                                                            \
        }                                                                                      \
    } while (0)

#define ASSERT_EQ(a, b)                                                                        \
    do {                                                                                       \
        if ((a) != (b)) {                                                                      \
            std::fprintf(stderr, "FAIL %s:%d: %s != %s (%lld vs %lld)\n", __FILE__, __LINE__,  \
                         #a, #b, (long long)(a), (long long)(b));                              \
            g_failed++;                                                                        \
            return;                                                                            \
        }                                                                                      \
    } while (0)

static void run_test(const char *name, void (*fn)()) {
    int before = g_failed;
    fn();
    if (g_failed == before) {
        g_passed++;
        std::printf("[PASS] %s\n", name);
    }
}

/* 1. Multi-band Tuning & Wrapping (FM 64-108MHz, AM 520-1710kHz, NOAA 7 channels) */
static void test_band_tuning_and_wrap() {
    sa_tuner_state_t st;
    sa_tuner_init(&st, 100U, 10U);
    ASSERT_EQ(st.band, SA_BAND_FM);
    ASSERT_TRUE(sa_tuner_tune(&st, SA_BAND_FM, 64000U));
    ASSERT_EQ(sa_tuner_step(&st, -1), 108000U); /* wrap low -> high */
    ASSERT_EQ(sa_tuner_step(&st, +1), 64000U);  /* wrap high -> low */
    ASSERT_TRUE(!sa_tuner_tune(&st, SA_BAND_FM, 63900U));
    ASSERT_TRUE(!sa_tuner_tune(&st, SA_BAND_FM, 108100U));

    ASSERT_TRUE(sa_tuner_tune(&st, SA_BAND_AM, 520U));
    ASSERT_EQ(sa_tuner_step(&st, -1), 1710U);
    ASSERT_EQ(sa_tuner_step(&st, +2), 530U);
    ASSERT_TRUE(!sa_tuner_tune(&st, SA_BAND_AM, 1750U));

    ASSERT_TRUE(sa_tuner_set_band(&st, SA_BAND_NOAA_WB));
    ASSERT_EQ(st.freq_khz, 162400U);
    ASSERT_TRUE(sa_tuner_tune_noaa_channel(&st, 6U));
    ASSERT_EQ(st.freq_khz, 162550U);
    ASSERT_EQ(sa_tuner_step(&st, +1), 162400U);
    ASSERT_EQ(sa_tuner_noaa_freq_to_index(162475U), 3);
    ASSERT_TRUE(!sa_tuner_tune(&st, SA_BAND_NOAA_WB, 162410U));
}

/* 2. Auto-Scan with Adjacent Peak Dedup & Descending RSSI Sorting */
struct MockRfWorld {
    struct Signal {
        sa_band_t band;
        uint32_t freq_khz;
        int8_t rssi;
        int8_t snr;
    };
    std::vector<Signal> signals;
};

static bool mock_rf_probe(sa_band_t band, uint32_t freq_khz, sa_signal_metrics_t *out, void *ctx) {
    auto *w = static_cast<MockRfWorld *>(ctx);
    out->valid_carrier = false;
    out->rssi_dbuv = 5;
    out->snr_db = 0;
    for (const auto &s : w->signals) {
        if (s.band == band && s.freq_khz == freq_khz) {
            out->valid_carrier = true;
            out->rssi_dbuv = s.rssi;
            out->snr_db = s.snr;
            return true;
        }
    }
    return true;
}

static void test_auto_scan_and_rssi_sort() {
    MockRfWorld world;
    world.signals = {
        {SA_BAND_FM, 88500U, 32, 12},
        {SA_BAND_FM, 98400U, 41, 14}, /* adjacent shoulder to 98.5 */
        {SA_BAND_FM, 98500U, 58, 26}, /* strongest peak */
        {SA_BAND_FM, 103700U, 46, 18},
        {SA_BAND_FM, 106100U, 15, 3}, /* below threshold */
        {SA_BAND_NOAA_WB, 162400U, 28, 10},
        {SA_BAND_NOAA_WB, 162550U, 52, 22},
    };

    sa_station_t fm_found[16];
    size_t n_fm = sa_scanner_auto_scan(SA_BAND_FM, 100U, 22, 6, mock_rf_probe, &world, fm_found, 16);
    ASSERT_EQ(n_fm, 3U);
    /* Must be sorted descending by RSSI and deduped 98.4 into 98.5 */
    ASSERT_EQ(fm_found[0].freq_khz, 98500U);
    ASSERT_EQ(fm_found[0].rssi_dbuv, 58);
    ASSERT_EQ(fm_found[1].freq_khz, 103700U);
    ASSERT_EQ(fm_found[2].freq_khz, 88500U);

    sa_station_t wx_found[7];
    size_t n_wx = sa_scanner_auto_scan(SA_BAND_NOAA_WB, 25U, 20, 6, mock_rf_probe, &world, wx_found, 7);
    ASSERT_EQ(n_wx, 2U);
    ASSERT_EQ(wx_found[0].freq_khz, 162550U);
    ASSERT_EQ(wx_found[1].freq_khz, 162400U);
}

/* 3. Persistent Channel Store + Binary Serialization + CRC32 Tamper Rejection */
static void test_channel_store_persistence_and_crc() {
    sa_channel_store_t store;
    sa_store_init(&store);

    sa_station_t s1{SA_BAND_FM, 94900U, 42, 16, "KUOW Emergency"};
    sa_station_t s2{SA_BAND_NOAA_WB, 162550U, 55, 24, "KHB60 Seattle"};
    sa_station_t s3{SA_BAND_AM, 710U, 36, 11, "KIRO News AM"};
    ASSERT_TRUE(sa_store_upsert(&store, &s1));
    ASSERT_TRUE(sa_store_upsert(&store, &s2));
    ASSERT_TRUE(sa_store_upsert(&store, &s3));
    ASSERT_EQ(store.count, 3U);

    /* Upsert existing updates in place without duplicating */
    s1.rssi_dbuv = 61;
    ASSERT_TRUE(sa_store_upsert(&store, &s1));
    ASSERT_EQ(store.count, 3U);
    ASSERT_EQ(sa_store_find(&store, SA_BAND_FM, 94900U)->rssi_dbuv, 61);

    sa_store_sort_by_rssi_desc(&store);
    ASSERT_EQ(store.entries[0].freq_khz, 94900U);
    ASSERT_EQ(store.entries[1].freq_khz, 162550U);
    ASSERT_EQ(store.entries[2].freq_khz, 710U);

    /* Round-trip binary serialization */
    size_t sz = sa_store_serialized_size(&store);
    std::vector<uint8_t> blob(sz);
    ASSERT_EQ(sa_store_serialize(&store, blob.data(), blob.size()), sz);

    sa_channel_store_t restored;
    ASSERT_TRUE(sa_store_deserialize(&restored, blob.data(), blob.size()));
    ASSERT_EQ(restored.count, 3U);
    ASSERT_EQ(std::strcmp(restored.entries[1].label, "KHB60 Seattle"), 0);

    /* Flip 1 bit in payload -> CRC32 must reject corrupted NVS blob */
    blob[sz - 5] ^= 0x04U;
    ASSERT_TRUE(!sa_store_deserialize(&restored, blob.data(), blob.size()));

    /* Removal */
    ASSERT_TRUE(sa_store_remove(&store, SA_BAND_AM, 710U));
    ASSERT_EQ(store.count, 2U);
    ASSERT_TRUE(sa_store_find(&store, SA_BAND_AM, 710U) == nullptr);
}

/* 4. 1050 Hz NOAA Alert Tone Goertzel Detection, Sideband Rejection & Auto-Wake */
static void fill_sine(std::vector<int16_t> &buf, double freq_hz, double amp, double noise_amp, uint32_t seed) {
    uint32_t rng = seed;
    for (size_t i = 0; i < buf.size(); ++i) {
        double phase = 2.0 * M_PI * freq_hz * static_cast<double>(i) / static_cast<double>(SA_ALERT_SAMPLE_RATE_HZ);
        rng = rng * 1664525U + 1013904223U;
        double n = (static_cast<double>(rng & 0xFFFFU) / 32768.0) - 1.0;
        double sample = amp * std::sin(phase) + noise_amp * n;
        if (sample > 0.99) sample = 0.99;
        if (sample < -0.99) sample = -0.99;
        buf[i] = static_cast<int16_t>(sample * 32767.0);
    }
}

static void wake_counter_cb(void *ctx, float purity, float ratio) {
    (void)purity;
    (void)ratio;
    auto *cnt = static_cast<int *>(ctx);
    (*cnt)++;
}

static void test_goertzel_1050hz_detection_and_rejection() {
    int wake_count = 0;
    sa_goertzel_1050_t det;
    sa_goertzel_init(&det, 4U, wake_counter_cb, &wake_count);

    std::vector<int16_t> pcm(SA_ALERT_BLOCK_SAMPLES);

    /* Reject off-frequency tones (950 Hz and 1150 Hz) */
    fill_sine(pcm, 950.0, 0.7, 0.0, 1U);
    for (int f = 0; f < 6; ++f) {
        ASSERT_TRUE(!sa_goertzel_process_block(&det, pcm.data(), pcm.size()));
    }
    fill_sine(pcm, 1150.0, 0.7, 0.0, 2U);
    for (int f = 0; f < 6; ++f) {
        ASSERT_TRUE(!sa_goertzel_process_block(&det, pcm.data(), pcm.size()));
    }

    /* Reject broadband white noise */
    fill_sine(pcm, 0.0, 0.0, 0.6, 3U);
    for (int f = 0; f < 6; ++f) {
        ASSERT_TRUE(!sa_goertzel_process_block(&det, pcm.data(), pcm.size()));
    }
    ASSERT_EQ(wake_count, 0);

    /* Detect genuine 1050 Hz NOAA alert tone even with moderate RF static (SNR ~ +8 dB) */
    fill_sine(pcm, 1050.0, 0.55, 0.22, 42U);
    bool fired = false;
    for (int f = 0; f < 4; ++f) {
        fired = sa_goertzel_process_block(&det, pcm.data(), pcm.size());
    }
    ASSERT_TRUE(fired);
    ASSERT_TRUE(det.speaker_wake_latched);
    ASSERT_EQ(wake_count, 1);

    /* Subsequent frames keep alert latched without re-firing wake callback */
    ASSERT_TRUE(sa_goertzel_process_block(&det, pcm.data(), pcm.size()));
    ASSERT_EQ(wake_count, 1);

    /* Acknowledge clears latch */
    sa_goertzel_acknowledge_alert(&det);
    ASSERT_TRUE(!det.alert_active);
    ASSERT_TRUE(!det.speaker_wake_latched);
}

/* 5. NOAA 7-Channel Round-Robin Watch & Lock-on-Alert */
static void test_noaa_weather_watcher() {
    MockRfWorld world;
    world.signals = {
        {SA_BAND_NOAA_WB, 162425U, 30, 10},
        {SA_BAND_NOAA_WB, 162550U, 54, 21},
    };
    sa_noaa_watcher_t w;
    sa_noaa_watcher_init(&w, 1000U);

    /* Poll all 7 channels */
    for (int i = 0; i < 7; ++i) {
        ASSERT_TRUE(sa_noaa_watcher_tick(&w, 1000U, mock_rf_probe, &world, false));
    }
    ASSERT_EQ(w.strongest_ch, 6U); /* WX7 = 162.550 MHz */
    ASSERT_EQ(w.strongest_rssi, 54);
    ASSERT_TRUE(!w.locked_alert);

    /* Trigger 1050Hz alert -> locks watcher immediately */
    ASSERT_TRUE(sa_noaa_watcher_tick(&w, 100U, mock_rf_probe, &world, true));
    ASSERT_TRUE(w.locked_alert);
}

/* 6. Ultra-Low-Power Screen-Off Listening & Reverse 5V Reserve Cutoff */
static void test_power_manager_and_reserve() {
    sa_power_state_t pwr;
    sa_power_init(&pwr, 10000U);

    ASSERT_EQ(sa_power_mv_to_soc(4180U), 100U);
    ASSERT_EQ(sa_power_mv_to_soc(3700U), 50U);
    ASSERT_EQ(sa_power_mv_to_soc(3000U), 0U);

    /* Listening with no user input for 10s -> OLED off, speaker stays ON */
    sa_power_inputs_t in{3850U, 24, false, true, false, true, true, false};
    sa_power_update(&pwr, &in, 10000U);
    ASSERT_EQ(pwr.mode, SA_PWR_SCREEN_OFF_LISTEN);
    ASSERT_TRUE(!pwr.oled_enabled);
    ASSERT_TRUE(pwr.speaker_amp_enabled);
    ASSERT_TRUE(pwr.powerbank_5v_allowed);
    ASSERT_TRUE(pwr.charging_allowed);

    /* Battery drops to 3.30V -> USB-A 5V reverse phone charging blocked to protect radio */
    in.vbat_mv = 3300U;
    sa_power_update(&pwr, &in, 1000U);
    ASSERT_TRUE(!pwr.powerbank_5v_allowed);

    /* Cold temperature -5C -> Li-ion charging blocked safely */
    in.temp_c = -5;
    sa_power_update(&pwr, &in, 1000U);
    ASSERT_TRUE(!pwr.charging_allowed);

    /* 1050Hz Alert wake overrides screen-off sleep immediately */
    in.vbat_mv = 3700U;
    in.temp_c = 22;
    in.audio_active = false;
    in.alert_wake_active = true;
    sa_power_update(&pwr, &in, 100U);
    ASSERT_EQ(pwr.mode, SA_PWR_ACTIVE);
    ASSERT_TRUE(pwr.oled_enabled);
    ASSERT_TRUE(pwr.speaker_amp_enabled);
}

/* 7. Morse SOS Beacon (... --- ...) & 1W Spotlight Modes */
static void test_sos_beacon_and_spotlight() {
    sa_sos_beacon_t sos;
    sa_sos_init(&sos);

    sa_sos_set_active(&sos, true);
    /* Unit 0 (0ms): first dot of 'S' -> audio + red ON, white OFF */
    ASSERT_TRUE(sos.audio_siren_on);
    ASSERT_TRUE(sos.red_led_on);
    ASSERT_TRUE(!sos.white_led_on);

    /* Unit 1 (120ms): inter-dot gap -> OFF */
    sa_sos_tick(&sos, SA_MORSE_UNIT_MS);
    ASSERT_TRUE(!sos.audio_siren_on);

    /* Unit 8 (960ms): start of first dash of 'O' -> audio + red + white ON */
    sa_sos_tick(&sos, 7U * SA_MORSE_UNIT_MS);
    ASSERT_TRUE(sos.audio_siren_on);
    ASSERT_TRUE(sos.red_led_on);
    ASSERT_TRUE(sos.white_led_on);

    /* Cycle spotlight: OFF -> LOW(25%) -> HIGH(100%) -> STROBE -> OFF */
    sa_sos_cycle_spotlight(&sos);
    ASSERT_EQ(sos.spotlight_pwm_pct, 25U);
    sa_sos_cycle_spotlight(&sos);
    ASSERT_EQ(sos.spotlight_pwm_pct, 100U);
    sa_sos_cycle_spotlight(&sos);
    ASSERT_EQ(sos.spotlight_mode, SA_SPOTLIGHT_STROBE);
}

int main() {
    run_test("band_tuning_and_wrap", test_band_tuning_and_wrap);
    run_test("auto_scan_and_rssi_sort", test_auto_scan_and_rssi_sort);
    run_test("channel_store_persistence_and_crc", test_channel_store_persistence_and_crc);
    run_test("goertzel_1050hz_detection_and_rejection", test_goertzel_1050hz_detection_and_rejection);
    run_test("noaa_weather_watcher", test_noaa_weather_watcher);
    run_test("power_manager_and_reserve", test_power_manager_and_reserve);
    run_test("sos_beacon_and_spotlight", test_sos_beacon_and_spotlight);

    std::printf("\nSolarAlert Firmware Unit Tests: %d passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
