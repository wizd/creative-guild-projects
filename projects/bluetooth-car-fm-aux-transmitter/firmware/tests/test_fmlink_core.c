#include "fmlink_core.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int g_tests_run = 0;
static int g_tests_failed = 0;

#define EXPECT_TRUE(cond, msg) do { \
    g_tests_run++; \
    if (!(cond)) { \
        fprintf(stderr, "FAIL [%s:%d]: %s\n", __FILE__, __LINE__, msg); \
        g_tests_failed++; \
    } \
} while (0)

#define EXPECT_EQ_U32(actual, expected, msg) do { \
    g_tests_run++; \
    uint32_t _a = (uint32_t)(actual); \
    uint32_t _e = (uint32_t)(expected); \
    if (_a != _e) { \
        fprintf(stderr, "FAIL [%s:%d]: %s (got %u, expected %u)\n", __FILE__, __LINE__, msg, _a, _e); \
        g_tests_failed++; \
    } \
} while (0)

static void test_frequency_bounds_and_snapping(void) {
    EXPECT_TRUE(fmlink_freq_is_valid(87500U), "87.5 MHz lower edge valid");
    EXPECT_TRUE(fmlink_freq_is_valid(108000U), "108.0 MHz upper edge valid");
    EXPECT_TRUE(fmlink_freq_is_valid(97900U), "97.9 MHz valid");
    EXPECT_TRUE(!fmlink_freq_is_valid(87400U), "87.4 MHz below band rejected");
    EXPECT_TRUE(!fmlink_freq_is_valid(108100U), "108.1 MHz above band rejected");
    EXPECT_TRUE(!fmlink_freq_is_valid(88150U), "50 kHz off-grid rejected");

    EXPECT_EQ_U32(fmlink_freq_clamp_and_snap(76000U), 87500U, "Clamp below 87.5");
    EXPECT_EQ_U32(fmlink_freq_clamp_and_snap(112000U), 108000U, "Clamp above 108.0");
    EXPECT_EQ_U32(fmlink_freq_clamp_and_snap(88149U), 88100U, "Snap down to 0.1 MHz grid");
    EXPECT_EQ_U32(fmlink_freq_clamp_and_snap(88150U), 88200U, "Snap up to 0.1 MHz grid");
}

static void test_qn8027_and_kt0803l_registers(void) {
    qn8027_regs_t qn;

    /* 87.5 MHz -> CH = (87500 - 76000) / 50 = 230 = 0x0E6 */
    EXPECT_TRUE(qn8027_calc_regs(87500U, 0x20U, true, 50U, &qn), "QN8027 87.5 MHz calc");
    EXPECT_EQ_U32(qn.ch, 230U, "QN8027 87.5 MHz CH=230");
    EXPECT_EQ_U32(qn.reg_system_00, 0x20U, "QN8027 87.5 MHz REG00=0x20 (TX=1, Stereo, CH[9:8]=0)");
    EXPECT_EQ_U32(qn.reg_ch1_01, 0xE6U, "QN8027 87.5 MHz REG01=0xE6");
    EXPECT_EQ_U32(qn.reg_pac_04, 0x20U, "QN8027 safe PAC preserved");

    /* 108.0 MHz -> CH = (108000 - 76000) / 50 = 640 = 0x280; test PA clamping above QN8027_PAC_MAX_SAFE */
    EXPECT_TRUE(qn8027_calc_regs(108000U, 0x7FU, false, 75U, &qn), "QN8027 108.0 MHz calc");
    EXPECT_EQ_U32(qn.ch, 640U, "QN8027 108.0 MHz CH=640");
    EXPECT_EQ_U32(qn.reg_system_00, 0x32U, "QN8027 108.0 MHz REG00=0x32 (TX=1, Mono=1, CH[9:8]=2)");
    EXPECT_EQ_U32(qn.reg_ch1_01, 0x80U, "QN8027 108.0 MHz REG01=0x80");
    EXPECT_EQ_U32(qn.reg_gplt_02 & 0x80U, 0x80U, "QN8027 75us pre-emphasis bit set");
    EXPECT_EQ_U32(qn.reg_pac_04, QN8027_PAC_MAX_SAFE, "QN8027 micro-power ceiling strictly enforced");

    /* Invalid frequency rejected */
    EXPECT_TRUE(!qn8027_calc_regs(86000U, 0x20U, true, 50U, &qn), "QN8027 rejects 86.0 MHz");

    /* KT0803L 97.9 MHz -> CHSEL = 97900 / 50 = 1958 = 0x7A6 */
    kt0803l_regs_t kt;
    EXPECT_TRUE(kt0803l_calc_regs(97900U, 2U, 0x07U, true, 50U, &kt), "KT0803L 97.9 MHz calc");
    EXPECT_EQ_U32(kt.chsel, 1958U, "KT0803L 97.9 MHz CHSEL=1958");
    EXPECT_EQ_U32(kt.reg_00, 0xD3U, "KT0803L REG00 = CHSEL[8:1]");
    EXPECT_EQ_U32(kt.reg_01, ((0U << 7) | (KT0803L_RFGAIN_MAX_SAFE << 3) | 0x03U), "KT0803L RFGAIN clamped");
    EXPECT_EQ_U32(kt.reg_02 & 0x07U, 0x03U, "KT0803L REG02 CHSEL[11:9]=3");
    EXPECT_EQ_U32(kt.reg_04, 0x02U, "KT0803L Stereo + Bass Boost +6dB (level 2)");
}

static void test_rds_group_framing(void) {
    fmlink_rds_config_t cfg;
    memset(&cfg, 0, sizeof(cfg));
    cfg.enabled = true;
    cfg.pi_code = 0x54A8U;
    cfg.pty = 10U;
    fmlink_rds_sanitize_ps("FM\nCAR", cfg.ps);
    EXPECT_TRUE(strcmp(cfg.ps, "FM CAR  ") == 0, "RDS PS sanitizes control chars and pads to 8");

    fmlink_rds_group_t g0;
    EXPECT_TRUE(fmlink_rds_build_group_0a(&cfg, 0U, &g0), "RDS Group 0A seg 0");
    EXPECT_EQ_U32(g0.block_a, 0x54A8U, "RDS PI code in block A");
    EXPECT_EQ_U32(g0.block_d, (uint16_t)(('F' << 8) | 'M'), "RDS PS seg 0 chars 'FM'");
    EXPECT_TRUE(!fmlink_rds_build_group_0a(&cfg, 4U, &g0), "RDS Group 0A rejects seg >= 4");

    fmlink_rds_sanitize_rt("Driving Synthwave - Bluetooth A2DP", cfg.rt);
    fmlink_rds_group_t g2;
    EXPECT_TRUE(fmlink_rds_build_group_2a(&cfg, 0U, &g2), "RDS Group 2A seg 0");
    EXPECT_EQ_U32(g2.block_b & 0xF000U, 0x2000U, "RDS Group 2A type header");
    EXPECT_EQ_U32(g2.block_c, (uint16_t)(('D' << 8) | 'r'), "RDS RT chars 0..1");
    EXPECT_EQ_U32(g2.block_d, (uint16_t)(('i' << 8) | 'v'), "RDS RT chars 2..3");
    EXPECT_TRUE(!fmlink_rds_build_group_2a(&cfg, 16U, &g2), "RDS Group 2A rejects seg >= 16");
}

static void test_battery_voltage_diagnostics(void) {
    /* 11:1 divider (100k / 10k): 1.291V ADC -> 14.201V VBAT */
    uint32_t v142 = fmlink_batt_adc_mv_to_vbat_mv(1291U, 100000U, 10000U);
    EXPECT_EQ_U32(v142, 14201U, "11:1 ADC divider scaling at 14.2V");

    /* 12V exact boundary verification (<11.8V alarm, >14.8V alarm) */
    bool alarm = false;
    EXPECT_EQ_U32(fmlink_batt_classify(11190U, FMLINK_BATT_12V, &alarm), BATT_STATE_CRITICAL_LOW, "11.19V critical low");
    EXPECT_TRUE(alarm, "11.19V alarm=true");

    EXPECT_EQ_U32(fmlink_batt_classify(11790U, FMLINK_BATT_12V, &alarm), BATT_STATE_LOW_ALARM, "11.79V low alarm");
    EXPECT_TRUE(alarm, "11.79V alarm=true");

    EXPECT_EQ_U32(fmlink_batt_classify(11800U, FMLINK_BATT_12V, &alarm), BATT_STATE_NORMAL_STATIC, "11.80V static OK");
    EXPECT_TRUE(!alarm, "11.80V alarm=false");

    EXPECT_EQ_U32(fmlink_batt_classify(12600U, FMLINK_BATT_12V, &alarm), BATT_STATE_NORMAL_STATIC, "12.60V static healthy");
    EXPECT_TRUE(!alarm, "12.60V alarm=false");

    EXPECT_EQ_U32(fmlink_batt_classify(14200U, FMLINK_BATT_12V, &alarm), BATT_STATE_CHARGING_OK, "14.20V alternator healthy");
    EXPECT_TRUE(!alarm, "14.20V alarm=false");

    EXPECT_EQ_U32(fmlink_batt_classify(14800U, FMLINK_BATT_12V, &alarm), BATT_STATE_CHARGING_OK, "14.80V upper OK edge");
    EXPECT_TRUE(!alarm, "14.80V alarm=false");

    EXPECT_EQ_U32(fmlink_batt_classify(14810U, FMLINK_BATT_12V, &alarm), BATT_STATE_OVERVOLT_ALARM, "14.81V overvolt alarm");
    EXPECT_TRUE(alarm, "14.81V alarm=true");

    /* 24V truck auto-detection & thresholds */
    fmlink_batt_monitor_t mon;
    fmlink_batt_init(&mon);
    fmlink_batt_update(&mon, 27600U);
    EXPECT_EQ_U32(mon.system_voltage, FMLINK_BATT_24V, "Auto-detect 24V truck system");
    EXPECT_EQ_U32(mon.state, BATT_STATE_CHARGING_OK, "27.6V 24V charging healthy");
    EXPECT_TRUE(!mon.alarm_active, "27.6V no alarm");

    EXPECT_EQ_U32(fmlink_batt_classify(23500U, FMLINK_BATT_24V, &alarm), BATT_STATE_LOW_ALARM, "23.5V 24V low alarm");
    EXPECT_TRUE(alarm, "23.5V 24V alarm=true");
    EXPECT_EQ_U32(fmlink_batt_classify(29700U, FMLINK_BATT_24V, &alarm), BATT_STATE_OVERVOLT_ALARM, "29.7V 24V overvolt alarm");
    EXPECT_TRUE(alarm, "29.7V 24V alarm=true");
}

static void test_presets_bt_rotary_and_protocol(void) {
    fmlink_preset_store_t st;
    fmlink_presets_init_defaults(&st);
    EXPECT_TRUE(fmlink_presets_validate(&st), "Default presets CRC valid");
    EXPECT_TRUE(fmlink_presets_set_slot(&st, 1U, 100300U), "Update preset slot 1 to 100.3 MHz");
    EXPECT_EQ_U32(fmlink_presets_cycle_next(&st), 100300U, "Cycle next reaches slot 1 (100.3)");
    EXPECT_EQ_U32(fmlink_presets_cycle_next(&st), 107700U, "Cycle next reaches slot 2 (107.7)");
    EXPECT_EQ_U32(fmlink_presets_cycle_next(&st), 88100U, "Cycle wraps to slot 0 (88.1)");

    /* Corrupt CRC detection */
    st.presets_khz[0] = 90000U;
    EXPECT_TRUE(!fmlink_presets_validate(&st), "Corrupted preset bank fails CRC16 check");

    /* Bluetooth auto-reconnect backoff */
    uint8_t mac[6] = {0xAA, 0xBB, 0xCC, 0x11, 0x22, 0x33};
    fmlink_bt_fsm_t bt;
    fmlink_bt_init(&bt, mac, true);
    EXPECT_EQ_U32(bt.state, BT_FSM_RECONNECTING, "Starts reconnecting when last MAC exists");
    EXPECT_TRUE(fmlink_bt_tick(&bt, 100U), "Attempt 1 triggers immediately");
    EXPECT_TRUE(!fmlink_bt_tick(&bt, 1500U), "Backoff waits 2000ms before attempt 2");
    EXPECT_TRUE(fmlink_bt_tick(&bt, 2200U), "Attempt 2 triggers after 2000ms");
    fmlink_bt_on_connect(&bt, mac);
    EXPECT_EQ_U32(bt.state, BT_FSM_CONNECTED, "Connect transitions to BT_FSM_CONNECTED");
    EXPECT_EQ_U32(bt.retry_count, 0U, "Retry count resets on connect");

    /* Rotary blind-op gestures */
    EXPECT_EQ_U32(fmlink_rotary_map_gesture(ROTARY_CLICK_DOUBLE, false), UI_ACTION_AVRCP_NEXT, "Double click = Next Track");
    EXPECT_EQ_U32(fmlink_rotary_map_gesture(ROTARY_CLICK_TRIPLE, false), UI_ACTION_AVRCP_PREV, "Triple click = Prev Track");
    EXPECT_EQ_U32(fmlink_rotary_map_gesture(ROTARY_LONG_PRESS, false), UI_ACTION_CYCLE_PRESET, "Long press = Cycle Preset");
    EXPECT_EQ_U32(fmlink_rotary_map_gesture(ROTARY_CW, true), UI_ACTION_FREQ_UP, "CW in tune mode = Freq Up");

    /* Serial protocol integration */
    fmlink_device_state_t dev;
    fmlink_device_init(&dev);
    char resp[384];
    EXPECT_TRUE(fmlink_serial_handle_line(&dev, "{\"cmd\":\"SET_FREQ\",\"freq_khz\":101500}", resp, sizeof(resp)), "SET_FREQ accepted");
    EXPECT_TRUE(strstr(resp, "\"freq_khz\":101500") != NULL, "Response echoes 101500 kHz");
    EXPECT_TRUE(!fmlink_serial_handle_line(&dev, "{\"cmd\":\"SET_FREQ\",\"freq_khz\":70000}", resp, sizeof(resp)), "Out-of-band SET_FREQ rejected");
    EXPECT_TRUE(fmlink_serial_handle_line(&dev, "{\"cmd\":\"SET_EQ\",\"bass_boost\":3,\"stereo\":true,\"preemphasis_us\":50}", resp, sizeof(resp)), "SET_EQ accepted");
    EXPECT_TRUE(strstr(resp, "\"bass_boost\":3") != NULL, "Response echoes bass_boost=3");
}

int main(void) {
    test_frequency_bounds_and_snapping();
    test_qn8027_and_kt0803l_registers();
    test_rds_group_framing();
    test_battery_voltage_diagnostics();
    test_presets_bt_rotary_and_protocol();

    printf("FM-Link Car Firmware Core Unit Tests: %d passed, %d failed (total %d assertions)\n",
           g_tests_run - g_tests_failed, g_tests_failed, g_tests_run);
    return (g_tests_failed == 0) ? EXIT_SUCCESS : EXIT_FAILURE;
}
