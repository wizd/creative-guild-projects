/**
 * AirProbe Firmware Core — Comprehensive Host Unit Test Suite.
 * Compiled natively with GCC (-std=c11 -Wall -Wextra -Werror -fsanitize=address,undefined).
 */

#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "ap_config.h"
#include "ap_trigger.h"
#include "ap_remote_bitbang.h"
#include "ap_cmsis_dap.h"
#include "ap_uart_bridge.h"
#include "ap_vref_monitor.h"

static int g_passed = 0;

#define RUN_TEST(fn) do { \
    fn(); \
    g_passed++; \
    printf("  [PASS] %s\n", #fn); \
} while (0)

/* 1. Trigger Engine: Rising / Falling Edge + Pre-trigger Ring Wraparound */
static void test_trigger_rising_edge_pretrigger(void) {
    uint8_t ring[64];
    ap_trig_cfg_t cfg = {
        .type = AP_TRIG_RISING_EDGE,
        .channel = 2, /* bit 2 (0x04) */
        .pattern_mask = 0,
        .pattern_value = 0,
        .pre_trigger_pct = 25, /* 16 pre-trigger samples */
    };
    ap_capture_engine_t eng;
    assert(ap_capture_init(&eng, ring, sizeof(ring), &cfg));
    ap_capture_arm(&eng);

    /* Feed 100 low samples (forces multiple ring wraparounds), then rising edge at index 100, then 60 high samples */
    uint8_t stream[200];
    for (int i = 0; i < 100; i++) stream[i] = (uint8_t)(i & 0x03); /* CH2 = 0 */
    for (int i = 100; i < 200; i++) stream[i] = (uint8_t)(0x04 | (i & 0x03)); /* CH2 = 1 */

    size_t consumed = ap_capture_feed(&eng, stream, sizeof(stream));
    assert(eng.triggered);
    assert(eng.complete);
    /* Should stop right after 100 + (64 - 16 - 1) + 1 = 148 samples */
    assert(consumed == 148);

    uint8_t out[64];
    size_t out_len = 0;
    size_t trig_idx = 0;
    assert(ap_capture_extract(&eng, out, sizeof(out), &out_len, &trig_idx));
    assert(out_len == 64);
    assert(trig_idx == 16);
    assert((out[trig_idx - 1] & 0x04) == 0);
    assert((out[trig_idx] & 0x04) == 0x04);
    assert(memcmp(out, stream + (100 - 16), 64) == 0);
}

static void test_trigger_falling_edge_and_pattern(void) {
    uint8_t ring[32];
    ap_trig_cfg_t cfg = {
        .type = AP_TRIG_FALLING_EDGE,
        .channel = 0,
        .pre_trigger_pct = 50,
    };
    ap_capture_engine_t eng;
    assert(ap_capture_init(&eng, ring, sizeof(ring), &cfg));
    ap_capture_arm(&eng);

    uint8_t stream[64];
    memset(stream, 0x01, 25);
    memset(stream + 25, 0x00, 39);
    ap_capture_feed(&eng, stream, sizeof(stream));
    assert(eng.complete);

    uint8_t out[32];
    size_t out_len = 0, trig_idx = 0;
    assert(ap_capture_extract(&eng, out, sizeof(out), &out_len, &trig_idx));
    assert(out_len == 32);
    assert(trig_idx == 16);
    assert(out[15] == 0x01 && out[16] == 0x00);

    /* Multi-channel pattern trigger (e.g., CS#=0 on CH4, SCLK=1 on CH5 -> mask 0x30, val 0x20) */
    ap_trig_cfg_t pcfg = {
        .type = AP_TRIG_PATTERN,
        .pattern_mask = 0x30,
        .pattern_value = 0x20,
        .pre_trigger_pct = 25,
    };
    assert(ap_capture_init(&eng, ring, sizeof(ring), &pcfg));
    ap_capture_arm(&eng);
    uint8_t pstream[64];
    memset(pstream, 0x10, 20); /* CS#=1, SCLK=0 */
    pstream[20] = 0x2F;        /* CS#=0, SCLK=1 -> match! */
    memset(pstream + 21, 0x00, 43);
    ap_capture_feed(&eng, pstream, sizeof(pstream));
    assert(eng.complete);
    assert(ap_capture_extract(&eng, out, sizeof(out), &out_len, &trig_idx));
    assert(trig_idx == 8);
    assert(out[trig_idx] == 0x2F);
}

/* 2. RLE Compression, CRC32 & APWF Binary Frame Roundtrip + Tamper Detection */
static void test_rle_and_apwf_frame_roundtrip(void) {
    uint8_t raw[1024];
    for (int i = 0; i < 400; i++) raw[i] = 0xAA;
    for (int i = 400; i < 700; i++) raw[i] = 0x55;
    for (int i = 700; i < 1024; i++) raw[i] = (uint8_t)(i & 0xFF);

    /* Known IEEE 802.3 CRC32 test vector: "123456789" -> 0xCBF43926 */
    const uint8_t tv[] = "123456789";
    assert(ap_crc32(tv, 9) == 0xCBF43926U);

    apwf_meta_t meta = {
        .version = APWF_VERSION,
        .encoding = APWF_ENC_RLE,
        .channel_mask = 0xFF,
        .flags = APWF_FLAG_TRIGGERED,
        .sample_rate_hz = 10000000U,
        .sample_count = sizeof(raw),
        .trigger_index = 256,
        .vref_mv = 3310,
    };
    uint8_t frame[2048];
    size_t flen = apwf_pack_frame(&meta, raw, sizeof(raw), true, frame, sizeof(frame));
    assert(flen > 0);
    /* Verify RLE actually compressed the long runs */
    assert(frame[5] == APWF_ENC_RLE);
    assert(flen < sizeof(raw));

    apwf_meta_t dec_meta;
    uint8_t dec_raw[1024];
    size_t dec_len = 0;
    assert(apwf_unpack_frame(frame, flen, &dec_meta, dec_raw, sizeof(dec_raw), &dec_len));
    assert(dec_len == sizeof(raw));
    assert(dec_meta.sample_rate_hz == 10000000U);
    assert(dec_meta.trigger_index == 256U);
    assert(dec_meta.vref_mv == 3310U);
    assert(memcmp(raw, dec_raw, sizeof(raw)) == 0);

    /* Flip 1 bit in payload -> CRC32 must reject frame */
    frame[APWF_HEADER_BYTES + 3] ^= 0x01;
    assert(!apwf_unpack_frame(frame, flen, &dec_meta, dec_raw, sizeof(dec_raw), &dec_len));
}

/* 3. OpenOCD remote_bitbang + SWD Switch Sequence */
typedef struct {
    int last_tck, last_tms, last_tdi;
    int last_trst, last_srst;
    int led;
    int tdo_seq[8];
    int tdo_idx;
    uint8_t swd_bits[160];
    int swd_count;
} mock_jtag_t;

static void m_write_jtag(void *ctx, int tck, int tms, int tdi) {
    mock_jtag_t *m = (mock_jtag_t *)ctx;
    m->last_tck = tck; m->last_tms = tms; m->last_tdi = tdi;
}
static void m_write_reset(void *ctx, int trst, int srst) {
    mock_jtag_t *m = (mock_jtag_t *)ctx;
    m->last_trst = trst; m->last_srst = srst;
}
static int m_read_tdo(void *ctx) {
    mock_jtag_t *m = (mock_jtag_t *)ctx;
    return m->tdo_seq[m->tdo_idx++ % 8];
}
static void m_set_led(void *ctx, int on) { ((mock_jtag_t *)ctx)->led = on; }
static void m_swd_write(void *ctx, int bit) {
    mock_jtag_t *m = (mock_jtag_t *)ctx;
    if (m->swd_count < 160) m->swd_bits[m->swd_count++] = (uint8_t)bit;
}

static void test_openocd_remote_bitbang(void) {
    mock_jtag_t mock;
    memset(&mock, 0, sizeof(mock));
    int seq[8] = {1, 0, 1, 1, 0, 0, 1, 0};
    memcpy(mock.tdo_seq, seq, sizeof(seq));

    ap_bitbang_hal_t hal = {
        .write_jtag = m_write_jtag,
        .write_reset = m_write_reset,
        .read_tdo = m_read_tdo,
        .set_led = m_set_led,
        .swd_write_bit = m_swd_write,
        .swd_read_bit = NULL,
        .ctx = &mock,
    };
    ap_bitbang_t bb;
    ap_bitbang_init(&bb, &hal);

    const uint8_t cmds[] = "B047R5RuRQ";
    uint8_t resp[16];
    size_t rlen = ap_bitbang_process(&bb, cmds, sizeof(cmds) - 1, resp, sizeof(resp));
    assert(rlen == 3);
    assert(memcmp(resp, "101", 3) == 0);
    assert(mock.last_tck == 1 && mock.last_tms == 0 && mock.last_tdi == 1); /* '5' = 0b101 */
    assert(mock.last_trst == 1 && mock.last_srst == 1); /* 'u' */
    assert(mock.led == 1);
    assert(bb.quit_requested == true);

    /* Verify ARM CoreSight JTAG-to-SWD switch sequence (52x1 + 0xE79E + 52x1 + 2x0 = 122 bits) */
    ap_bitbang_jtag_to_swd(&bb);
    assert(mock.swd_count == 122);
    uint16_t decoded = 0;
    for (int i = 0; i < 16; i++) {
        decoded |= (uint16_t)(mock.swd_bits[52 + i] << i);
    }
    assert(decoded == 0xE79EU);
    assert(mock.swd_bits[120] == 0 && mock.swd_bits[121] == 0);
}

/* 4. CMSIS-DAP v2 Command Dispatcher */
static void test_cmsis_dap_dispatcher(void) {
    ap_cmsis_dap_t dap;
    ap_dap_init(&dap, NULL);
    uint8_t resp[64];

    /* DAP_Info Product Name */
    uint8_t req_info[] = {ID_DAP_INFO, 0x02};
    size_t n = ap_dap_execute(&dap, req_info, sizeof(req_info), resp, sizeof(resp));
    assert(n > 4 && resp[0] == ID_DAP_INFO);
    assert(strstr((const char *)(resp + 2), "AirProbe") != NULL);

    /* DAP_Connect SWD */
    uint8_t req_conn[] = {ID_DAP_CONNECT, DAP_PORT_SWD};
    n = ap_dap_execute(&dap, req_conn, sizeof(req_conn), resp, sizeof(resp));
    assert(n == 2 && resp[1] == DAP_PORT_SWD && dap.active_port == DAP_PORT_SWD);

    /* DAP_SWJ_Clock 4 MHz */
    uint8_t req_clk[] = {ID_DAP_SWJ_CLOCK, 0x00, 0x09, 0x3D, 0x00}; /* 4,000,000 Hz */
    n = ap_dap_execute(&dap, req_clk, sizeof(req_clk), resp, sizeof(resp));
    assert(n == 2 && resp[1] == DAP_OK && dap.clock_hz == 4000000U);

    /* DAP_SWD_Configure (turnaround=2, data_phase=true -> 0x05) */
    uint8_t req_cfg[] = {ID_DAP_SWD_CONFIGURE, 0x05};
    n = ap_dap_execute(&dap, req_cfg, sizeof(req_cfg), resp, sizeof(resp));
    assert(n == 2 && resp[1] == DAP_OK && dap.swd_turnaround == 2 && dap.swd_data_phase);

    /* DAP_Disconnect */
    uint8_t req_disc[] = {ID_DAP_DISCONNECT};
    n = ap_dap_execute(&dap, req_disc, sizeof(req_disc), resp, sizeof(resp));
    assert(n == 2 && resp[1] == DAP_OK && dap.active_port == DAP_PORT_DISABLED);
}

/* 5. Dual-Channel Wireless UART Bridge */
static void test_dual_uart_bridge(void) {
    ap_uart_bridge_t br;
    uint8_t rx0[16], tx0[16], rx1[16], tx1[16];
    assert(ap_uart_bridge_init_ch(&br, 0, rx0, sizeof(rx0), tx0, sizeof(tx0), 115200));
    assert(ap_uart_bridge_init_ch(&br, 1, rx1, sizeof(rx1), tx1, sizeof(tx1), 921600));

    const uint8_t msg0[] = "HELLO_UART0";
    assert(ap_uart_bridge_rx_from_hw(&br, 0, msg0, 11) == 11);
    uint8_t out[32];
    assert(ap_uart_bridge_rx_to_net(&br, 0, out, sizeof(out)) == 11);
    assert(memcmp(out, msg0, 11) == 0);

    /* Verify overflow tracking on small ring */
    uint8_t burst[20];
    memset(burst, 'A', sizeof(burst));
    assert(ap_uart_bridge_tx_from_net(&br, 1, burst, sizeof(burst)) == 16);
    assert(br.ch[1].tx_ring.overflow_drops == 4);
    assert(ap_uart_bridge_tx_to_hw(&br, 1, out, 8) == 8);
    assert(ap_ring_used(&br.ch[1].tx_ring) == 8);
}

/* 6. Target VREF ADC Monitor & Mutual-Exclusion Mode Safety Guard */
static void test_vref_and_mode_safety_guard(void) {
    /* 1.8V target -> ADC pin sees 900mV */
    ap_vref_status_t v18 = ap_vref_evaluate(900);
    assert(v18.target_vref_mv == 1800 && v18.domain == AP_VREF_DOMAIN_1V8 && v18.safe_for_oe);

    /* 3.3V target -> ADC pin sees 1655mV */
    ap_vref_status_t v33 = ap_vref_evaluate(1655);
    assert(v33.target_vref_mv == 3310 && v33.domain == AP_VREF_DOMAIN_3V3 && v33.safe_for_oe);

    /* 5.0V target -> ADC pin sees 2500mV */
    ap_vref_status_t v50 = ap_vref_evaluate(2500);
    assert(v50.target_vref_mv == 5000 && v50.domain == AP_VREF_DOMAIN_5V0 && v50.safe_for_oe);

    /* Fault conditions: 0.8V undervolt & 6.0V overvolt must lock OE */
    ap_vref_status_t v_lo = ap_vref_evaluate(400);
    assert(!v_lo.safe_for_oe && v_lo.domain == AP_VREF_DOMAIN_UNDERVOLT);
    ap_vref_status_t v_hi = ap_vref_evaluate(3000);
    assert(!v_hi.safe_for_oe && v_hi.domain == AP_VREF_DOMAIN_OVERVOLT);

    /* Mutual exclusion: cannot switch directly between LA and SWD_JTAG without IDLE */
    assert(ap_mode_transition_allowed(AP_MODE_IDLE, AP_MODE_LOGIC_ANALYZER, true));
    assert(!ap_mode_transition_allowed(AP_MODE_LOGIC_ANALYZER, AP_MODE_SWD_JTAG_DEBUG, true));
    assert(!ap_mode_transition_allowed(AP_MODE_SWD_JTAG_DEBUG, AP_MODE_LOGIC_ANALYZER, true));
    assert(ap_mode_transition_allowed(AP_MODE_LOGIC_ANALYZER, AP_MODE_IDLE, true));
    assert(ap_mode_transition_allowed(AP_MODE_IDLE, AP_MODE_SWD_JTAG_DEBUG, true));
    assert(!ap_mode_transition_allowed(AP_MODE_IDLE, AP_MODE_SWD_JTAG_DEBUG, false));
}

int main(void) {
    printf("Running AirProbe ESP32-S3 Firmware Core Host Unit Tests...\n");
    RUN_TEST(test_trigger_rising_edge_pretrigger);
    RUN_TEST(test_trigger_falling_edge_and_pattern);
    RUN_TEST(test_rle_and_apwf_frame_roundtrip);
    RUN_TEST(test_openocd_remote_bitbang);
    RUN_TEST(test_cmsis_dap_dispatcher);
    RUN_TEST(test_dual_uart_bridge);
    RUN_TEST(test_vref_and_mode_safety_guard);
    printf("ALL %d FIRMWARE CORE UNIT TESTS PASSED (0 errors, ASan+UBSan clean).\n", g_passed);
    return 0;
}
