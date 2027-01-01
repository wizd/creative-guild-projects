#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "labelsnp_config.h"
#include "bitmap_packer.h"
#include "escpos_parser.h"
#include "thermal_planner.h"
#include "safety_fsm.h"

static int g_tests_run = 0;
static int g_tests_failed = 0;

#define ASSERT_TRUE(cond) do { \
    if (!(cond)) { \
        fprintf(stderr, "FAIL %s:%d: expected true: %s\n", __FILE__, __LINE__, #cond); \
        g_tests_failed++; \
        return; \
    } \
} while (0)

#define ASSERT_EQ(a, b) do { \
    long long _va = (long long)(a); \
    long long _vb = (long long)(b); \
    if (_va != _vb) { \
        fprintf(stderr, "FAIL %s:%d: %s (%lld) != %s (%lld)\n", __FILE__, __LINE__, #a, _va, #b, _vb); \
        g_tests_failed++; \
        return; \
    } \
} while (0)

#define RUN_TEST(fn) do { \
    int _before = g_tests_failed; \
    g_tests_run++; \
    fn(); \
    if (g_tests_failed == _before) { \
        printf("  [PASS] %s\n", #fn); \
    } \
} while (0)

/* --- 1. Bitmap Packing & Popcount Tests --- */
static void test_bitmap_pack_and_center(void) {
    uint8_t pixels[16] = {
        0, 255, 0, 255, 0, 0, 255, 255,   /* 10101100 = 0xAC */
        255, 255, 255, 255, 0, 0, 0, 0    /* 00001111 = 0x0F */
    };
    uint8_t packed[2] = {0};
    size_t n = ls_pack_mono_row(pixels, 16, 128, packed, sizeof(packed));
    ASSERT_EQ(n, 2);
    ASSERT_EQ(packed[0], 0xAC);
    ASSERT_EQ(packed[1], 0x0F);

    uint8_t line[LABELSNP_LINE_BYTES];
    ls_center_row(packed, 2, line);
    /* Centered in 48 bytes -> offset (48 - 2) / 2 = 23 */
    ASSERT_EQ(line[22], 0x00);
    ASSERT_EQ(line[23], 0xAC);
    ASSERT_EQ(line[24], 0x0F);
    ASSERT_EQ(line[25], 0x00);
    ASSERT_EQ(ls_popcount_line(line), 8);
    ASSERT_EQ(ls_popcount_group(line, 2), 4); /* byte 23 is in group 2 (bytes 16..23) */
    ASSERT_EQ(ls_popcount_group(line, 3), 4); /* byte 24 is in group 3 (bytes 24..31) */
}

/* --- 2. PackBits RLE Codec Round-Trip & Fuzz/Corruption Safety --- */
static void test_rle_roundtrip_and_compression(void) {
    uint8_t raw[192];
    memset(raw, 0x00, 64);          /* 64-byte white run */
    memset(raw + 64, 0xFF, 48);     /* 48-byte solid black bar */
    for (int i = 0; i < 32; ++i) {
        raw[112 + i] = (uint8_t)(i * 7 + 3); /* literal pattern */
    }
    memset(raw + 144, 0xAA, 48);    /* checkerboard run */

    uint8_t enc[256];
    size_t enc_len = ls_rle_encode(raw, sizeof(raw), enc, sizeof(enc));
    ASSERT_TRUE(enc_len > 0);
    ASSERT_TRUE(enc_len < 60); /* Should compress 192 bytes well under 60 bytes */

    uint8_t dec[192];
    memset(dec, 0x55, sizeof(dec));
    size_t dec_len = ls_rle_decode(enc, enc_len, dec, sizeof(dec));
    ASSERT_EQ(dec_len, sizeof(raw));
    ASSERT_EQ(memcmp(raw, dec, sizeof(raw)), 0);
}

static void test_rle_malformed_inputs_safe(void) {
    uint8_t out[16];
    /* Truncated literal run (claims 10 bytes, only 2 provided) */
    uint8_t bad1[] = { 0x09, 0xAA, 0xBB };
    ASSERT_EQ(ls_rle_decode(bad1, sizeof(bad1), out, sizeof(out)), 0);

    /* Truncated repeat run (missing value byte) */
    uint8_t bad2[] = { 0xF0 };
    ASSERT_EQ(ls_rle_decode(bad2, sizeof(bad2), out, sizeof(out)), 0);

    /* Output buffer overflow (repeat 50 bytes into 16-byte buffer) */
    uint8_t bad3[] = { (uint8_t)(int8_t)(-49), 0xFF };
    ASSERT_EQ(ls_rle_decode(bad3, sizeof(bad3), out, sizeof(out)), 0);

    /* Valid PackBits NOP (0x80) followed by 3x 0x42 */
    uint8_t nop_ok[] = { 0x80, (uint8_t)(int8_t)(-2), 0x42 };
    size_t n = ls_rle_decode(nop_ok, sizeof(nop_ok), out, sizeof(out));
    ASSERT_EQ(n, 3);
    ASSERT_EQ(out[0], 0x42);
    ASSERT_EQ(out[2], 0x42);
}

/* --- 3. ESC/POS Streaming Parser Tests (GS v 0, Text, Cut, Heat, RLE, 1-byte fragmentation) --- */
typedef struct {
    int init_cnt;
    int line_cnt;
    uint32_t total_feed_dots;
    int cut_cnt;
    uint16_t cfg_max_dots;
    uint16_t cfg_heat_us;
    uint16_t cfg_int_us;
    int err_cnt;
    uint8_t last_line[LABELSNP_LINE_BYTES];
} mock_printer_t;

static void cb_init(void *c) { ((mock_printer_t *)c)->init_cnt++; }
static void cb_line(void *c, const uint8_t l[LABELSNP_LINE_BYTES]) {
    mock_printer_t *m = (mock_printer_t *)c;
    m->line_cnt++;
    memcpy(m->last_line, l, LABELSNP_LINE_BYTES);
}
static void cb_feed(void *c, uint16_t d) { ((mock_printer_t *)c)->total_feed_dots += d; }
static void cb_cut(void *c, uint8_t mode) { (void)mode; ((mock_printer_t *)c)->cut_cnt++; }
static void cb_heat(void *c, uint16_t md, uint16_t hu, uint16_t iu) {
    mock_printer_t *m = (mock_printer_t *)c;
    m->cfg_max_dots = md; m->cfg_heat_us = hu; m->cfg_int_us = iu;
}
static void cb_err(void *c, int e) { (void)e; ((mock_printer_t *)c)->err_cnt++; }

static void test_escpos_gsv0_and_commands_fragmented(void) {
    mock_printer_t mock;
    memset(&mock, 0, sizeof(mock));
    ls_escpos_callbacks_t cbs = { &mock, cb_init, cb_line, cb_feed, cb_cut, cb_heat, cb_err };
    ls_escpos_parser_t parser;
    ls_escpos_init(&parser, &cbs);

    /* Build stream: ESC @ | ESC 7 15 90 25 | GS v 0 0 (w=4 bytes, h=2 rows) | ESC J 24 | GS V 66 10 */
    uint8_t stream[] = {
        0x1B, 0x40,
        0x1B, 0x37, 15, 90, 25,
        0x1D, 0x76, 0x30, 0x00, 4, 0, 2, 0,
        0xFF, 0x00, 0xAA, 0x55,
        0x0F, 0xF0, 0xCC, 0x33,
        0x1B, 0x4A, 24,
        0x1D, 0x56, 66, 10
    };

    /* Feed 1 byte at a time to verify BLE MTU fragmentation resilience */
    for (size_t i = 0; i < sizeof(stream); ++i) {
        ls_escpos_feed(&parser, &stream[i], 1);
    }

    ASSERT_EQ(mock.init_cnt, 1);
    ASSERT_EQ(mock.cfg_max_dots, 128);
    ASSERT_EQ(mock.cfg_heat_us, 900);
    ASSERT_EQ(mock.cfg_int_us, 250);
    ASSERT_EQ(mock.line_cnt, 2);
    /* Centered 4-byte row in 48 bytes -> offset 22 */
    ASSERT_EQ(mock.last_line[22], 0x0F);
    ASSERT_EQ(mock.last_line[23], 0xF0);
    ASSERT_EQ(mock.last_line[24], 0xCC);
    ASSERT_EQ(mock.last_line[25], 0x33);
    ASSERT_EQ(mock.total_feed_dots, 34); /* 24 + 10 */
    ASSERT_EQ(mock.cut_cnt, 1);
    ASSERT_EQ(mock.err_cnt, 0);
}

static void test_escpos_rle_vendor_stream(void) {
    mock_printer_t mock;
    memset(&mock, 0, sizeof(mock));
    ls_escpos_callbacks_t cbs = { &mock, cb_init, cb_line, cb_feed, cb_cut, cb_heat, cb_err };
    ls_escpos_parser_t parser;
    ls_escpos_init(&parser, &cbs);

    /* Create 4 rows of 48 bytes each (192 bytes raw) */
    uint8_t raw[192];
    memset(raw, 0x00, 48);
    memset(raw + 48, 0xFF, 48);
    memset(raw + 96, 0xAA, 48);
    memset(raw + 144, 0x5A, 48);

    uint8_t rle[128];
    size_t rle_len = ls_rle_encode(raw, sizeof(raw), rle, sizeof(rle));
    ASSERT_TRUE(rle_len > 0 && rle_len <= 16);

    uint8_t pkt[256];
    pkt[0] = 0x1F;
    pkt[1] = 0x11;
    pkt[2] = 48;
    pkt[3] = 4; pkt[4] = 0;
    pkt[5] = (uint8_t)(rle_len & 0xFF);
    pkt[6] = (uint8_t)(rle_len >> 8);
    memcpy(pkt + 7, rle, rle_len);

    ls_escpos_feed(&parser, pkt, 7 + rle_len);
    ASSERT_EQ(mock.err_cnt, 0);
    ASSERT_EQ(mock.line_cnt, 4);
    ASSERT_EQ(parser.rle_blocks_decoded, 1);
    ASSERT_EQ(mock.last_line[0], 0x5A);
    ASSERT_EQ(mock.last_line[47], 0x5A);
}

static void test_escpos_ascii_text_raster(void) {
    mock_printer_t mock;
    memset(&mock, 0, sizeof(mock));
    ls_escpos_callbacks_t cbs = { &mock, cb_init, cb_line, cb_feed, cb_cut, cb_heat, cb_err };
    ls_escpos_parser_t parser;
    ls_escpos_init(&parser, &cbs);

    const uint8_t msg[] = { 0x1B, 'a', 1, 'L', 'S', '-', '0', '8', '6', '\n' };
    ls_escpos_feed(&parser, msg, sizeof(msg));
    ASSERT_EQ(mock.line_cnt, 16); /* 8x16 font emits 16 dot rows */
    ASSERT_EQ(mock.err_cnt, 0);
}

/* --- 4. Partitioned Zone Heating Anti-Droop Planner Tests --- */
static void test_thermal_planner_partitioning_and_droop(void) {
    ls_thermal_planner_t tp;
    ls_thermal_planner_init(&tp, NULL); /* 128 dots/phase nominal */

    uint8_t solid_black[LABELSNP_LINE_BYTES];
    memset(solid_black, 0xFF, sizeof(solid_black)); /* 384 dots = 6 groups x 64 */

    /* Healthy VBAT 4000mV, VH 7400mV, 25C -> 128 dots/phase => 3 phases of 2 groups */
    ls_line_plan_t plan;
    ls_thermal_plan_line(&tp, solid_black, 4000, 7400, 250, &plan);
    ASSERT_EQ(plan.total_dots, 384);
    ASSERT_EQ(plan.phase_count, 3);
    ASSERT_EQ(plan.max_phase_dots, 128);
    ASSERT_EQ(plan.phases[0].strobe_mask, 0x03);
    ASSERT_EQ(plan.phases[1].strobe_mask, 0x0C);
    ASSERT_EQ(plan.phases[2].strobe_mask, 0x30);
    ASSERT_EQ(plan.phases[0].pulse_us, 900);

    /* Consecutive solid black line triggers 20% thermal history reduction */
    ls_line_plan_t plan_hist;
    ls_thermal_plan_line(&tp, solid_black, 4000, 7400, 250, &plan_hist);
    ASSERT_EQ(plan_hist.phases[0].pulse_us, 720); /* 900 * 0.80 = 720 us */

    /* Low VBAT 3500mV -> derates to 64 dots/phase => 6 phases of 1 group to prevent brownout */
    ls_thermal_planner_reset_history(&tp);
    ls_line_plan_t plan_lowbat;
    ls_thermal_plan_line(&tp, solid_black, 3500, 6800, 250, &plan_lowbat);
    ASSERT_EQ(plan_lowbat.phase_count, 6);
    ASSERT_EQ(plan_lowbat.max_phase_dots, 64);
    /* Voltage droop compensation: 900 * (7400/6800)^2 ~= 1065 us */
    ASSERT_TRUE(plan_lowbat.phases[0].pulse_us > 1040 && plan_lowbat.phases[0].pulse_us < 1090);

    /* Blank line emits 0 phases (zero energy wasted) */
    uint8_t blank[LABELSNP_LINE_BYTES];
    memset(blank, 0x00, sizeof(blank));
    ls_line_plan_t plan_blank;
    ls_thermal_plan_line(&tp, blank, 4000, 7400, 250, &plan_blank);
    ASSERT_EQ(plan_blank.phase_count, 0);
    ASSERT_EQ(plan_blank.total_dots, 0);
}

/* --- 5. NTC, Overheat Hysteresis, Paper-Out, Lid Interlock & Auto-Align FSM Tests --- */
static void test_safety_fsm_protections(void) {
    /* 1. NTC calibration check: at R_ntc == R_pullup == 30k => ADC = 2048 => 25.0 C */
    bool fault = false;
    int16_t t25 = ls_ntc_adc_to_cx10(2048, 30000, 30000, 3950, &fault);
    ASSERT_TRUE(!fault);
    ASSERT_TRUE(t25 >= 248 && t25 <= 252);

    /* Open/short circuit ADC check */
    ls_ntc_adc_to_cx10(5, 30000, 30000, 3950, &fault);
    ASSERT_TRUE(fault);
    ls_ntc_adc_to_cx10(4090, 30000, 30000, 3950, &fault);
    ASSERT_TRUE(fault);

    ls_safety_fsm_t fsm;
    ls_safety_init(&fsm);
    ls_sensor_sample_t ok = { .ntc_adc_raw = 2048, .vbat_mv = 3900, .vh_mv = 7400, .paper_present = true, .lid_closed = true };
    ASSERT_EQ(ls_safety_step(&fsm, &ok), LS_SAFETY_OK);
    ASSERT_TRUE(fsm.vh_enable && fsm.allow_strobe && fsm.allow_motor);

    /* Lid open immediately cuts VH & strobes */
    ls_sensor_sample_t lid = ok;
    lid.lid_closed = false;
    ASSERT_EQ(ls_safety_step(&fsm, &lid), LS_SAFETY_FAULT_LID_OPEN);
    ASSERT_TRUE(!fsm.vh_enable && !fsm.allow_strobe);

    /* Overheat hysteresis: ADC ~ 620 => ~70 C triggers lockout; stays latched at ~58 C (ADC ~ 900); clears at ~45 C (ADC ~ 1300) */
    ls_sensor_sample_t hot = ok;
    hot.ntc_adc_raw = 620;
    ASSERT_EQ(ls_safety_step(&fsm, &hot), LS_SAFETY_FAULT_OVERHEAT);
    ASSERT_TRUE(!fsm.vh_enable && !fsm.allow_strobe);

    ls_sensor_sample_t warm = ok;
    warm.ntc_adc_raw = 900; /* ~57 C: still above 50 C recovery threshold */
    ASSERT_EQ(ls_safety_step(&fsm, &warm), LS_SAFETY_FAULT_OVERHEAT);

    ls_sensor_sample_t cool = ok;
    cool.ntc_adc_raw = 1350; /* ~42 C: below 50 C recovery threshold */
    ASSERT_EQ(ls_safety_step(&fsm, &cool), LS_SAFETY_OK);
    ASSERT_TRUE(fsm.vh_enable && fsm.allow_strobe);

    /* Paper-out 3-sample debounce ignores brief 2-sample die-cut gap, faults on 3rd */
    ls_sensor_sample_t nopaper = ok;
    nopaper.paper_present = false;
    ASSERT_EQ(ls_safety_step(&fsm, &nopaper), LS_SAFETY_OK);
    ASSERT_EQ(ls_safety_step(&fsm, &nopaper), LS_SAFETY_OK);
    ASSERT_EQ(ls_safety_step(&fsm, &nopaper), LS_SAFETY_FAULT_PAPER_OUT);
    ASSERT_TRUE(!fsm.allow_strobe);

    /* Low battery cutoff (< 3300 mV) */
    ls_safety_init(&fsm);
    ls_sensor_sample_t lowv = ok;
    lowv.vbat_mv = 3250;
    ASSERT_EQ(ls_safety_step(&fsm, &lowv), LS_SAFETY_FAULT_VBAT_LOW);
    ASSERT_TRUE(!fsm.vh_enable);
}

static void test_auto_gap_alignment(void) {
    ls_gap_align_t al;
    ls_gap_align_start(&al, 100, 12);

    /* 10 steps on paper, 4 steps on die-cut gap, then paper resumes + 12 TOF steps */
    for (int i = 0; i < 10; ++i) ASSERT_EQ(ls_gap_align_step(&al, false), LS_ALIGN_SEEKING_GAP);
    ASSERT_EQ(ls_gap_align_step(&al, true), LS_ALIGN_SEEKING_GAP);
    ASSERT_EQ(ls_gap_align_step(&al, true), LS_ALIGN_EXITING_GAP);
    ASSERT_EQ(ls_gap_align_step(&al, true), LS_ALIGN_EXITING_GAP);
    ASSERT_EQ(ls_gap_align_step(&al, false), LS_ALIGN_EXITING_GAP);
    ASSERT_EQ(ls_gap_align_step(&al, false), LS_ALIGN_ADVANCING_TOF);
    for (int i = 0; i < 11; ++i) ASSERT_EQ(ls_gap_align_step(&al, false), LS_ALIGN_ADVANCING_TOF);
    ASSERT_EQ(ls_gap_align_step(&al, false), LS_ALIGN_DONE);

    /* Timeout test when no gap exists (continuous roll) */
    ls_gap_align_start(&al, 10, 5);
    ls_gap_align_state_t st = LS_ALIGN_SEEKING_GAP;
    for (int i = 0; i < 10; ++i) st = ls_gap_align_step(&al, false);
    ASSERT_EQ(st, LS_ALIGN_FAULT_TIMEOUT);
}

int main(void) {
    printf("Running LabelSnap BT Firmware Core Unit Tests (ASan + UBSan)...\n");
    RUN_TEST(test_bitmap_pack_and_center);
    RUN_TEST(test_rle_roundtrip_and_compression);
    RUN_TEST(test_rle_malformed_inputs_safe);
    RUN_TEST(test_escpos_gsv0_and_commands_fragmented);
    RUN_TEST(test_escpos_rle_vendor_stream);
    RUN_TEST(test_escpos_ascii_text_raster);
    RUN_TEST(test_thermal_planner_partitioning_and_droop);
    RUN_TEST(test_safety_fsm_protections);
    RUN_TEST(test_auto_gap_alignment);

    printf("Summary: %d tests run, %d failed.\n", g_tests_run, g_tests_failed);
    return g_tests_failed == 0 ? 0 : 1;
}
