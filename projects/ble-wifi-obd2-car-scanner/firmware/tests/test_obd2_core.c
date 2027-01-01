#include "can_types.h"
#include "elm327.h"
#include "isotp.h"
#include "obd2_dtc.h"
#include "obd2_pid.h"

#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

static int g_passed = 0;

#define ASSERT_TRUE(cond) do { \
    if (!(cond)) { \
        fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond); \
        return 1; \
    } \
} while (0)

#define ASSERT_NEAR(a, b, eps) ASSERT_TRUE(fabs((double)(a) - (double)(b)) <= (eps))

/* --- Mock CAN Bus for ELM327 End-to-End Tests --- */
typedef struct {
    can_frame_t tx_log[16];
    size_t tx_count;
    can_frame_t rx_queue[16];
    size_t rx_head;
    size_t rx_tail;
    uint32_t baudrate;
    bool is_extended;
    uint32_t vbat_mv;
    uint32_t now_ms;
} mock_can_t;

static void mock_push_rx(mock_can_t *m, const can_frame_t *f) {
    m->rx_queue[m->rx_tail++] = *f;
}

static bool mock_can_tx(void *ctx, const can_frame_t *frame, uint32_t timeout_ms) {
    (void)timeout_ms;
    mock_can_t *m = (mock_can_t *)ctx;
    if (m->tx_count < 16u) {
        m->tx_log[m->tx_count++] = *frame;
    }
    return true;
}

static bool mock_can_rx(void *ctx, can_frame_t *frame, uint32_t timeout_ms) {
    (void)timeout_ms;
    mock_can_t *m = (mock_can_t *)ctx;
    if (m->rx_head >= m->rx_tail) {
        return false;
    }
    *frame = m->rx_queue[m->rx_head++];
    return true;
}

static bool mock_can_configure(void *ctx, uint32_t baudrate, bool is_extended) {
    mock_can_t *m = (mock_can_t *)ctx;
    m->baudrate = baudrate;
    m->is_extended = is_extended;
    return true;
}

static uint32_t mock_read_vbat(void *ctx) {
    return ((mock_can_t *)ctx)->vbat_mv;
}

static uint32_t mock_now_ms(void *ctx) {
    mock_can_t *m = (mock_can_t *)ctx;
    m->now_ms += 10u;
    return m->now_ms;
}

static int test_isotp_single_frame(void) {
    isotp_rx_t rx;
    isotp_rx_reset(&rx);

    can_frame_t sf = {
        .id = 0x7E8u,
        .is_extended = false,
        .dlc = 8u,
        .data = {0x04, 0x41, 0x0C, 0x1A, 0xF8, 0x55, 0x55, 0x55}
    };
    ASSERT_TRUE(isotp_rx_feed(&rx, &sf, 100u, 1000u) == ISOTP_OK);
    ASSERT_TRUE(rx.expected_len == 4u);
    ASSERT_TRUE(rx.buf[0] == 0x41u && rx.buf[1] == 0x0Cu && rx.buf[2] == 0x1Au && rx.buf[3] == 0xF8u);
    g_passed++;
    return 0;
}

static int test_isotp_multiframe_reassembly_and_fc(void) {
    isotp_rx_t rx;
    isotp_rx_reset(&rx);

    /* Simulate 20-byte ISO-TP Mode 03 response carrying 9 DTCs (0x43, 0x09, 18 bytes) over 29-bit CAN */
    can_frame_t ff = {
        .id = 0x18DAF110u,
        .is_extended = true,
        .dlc = 8u,
        .data = {0x10, 0x14, 0x43, 0x09, 0x03, 0x00, 0x01, 0x71} /* len=20, 6 payload bytes */
    };
    ASSERT_TRUE(isotp_rx_feed(&rx, &ff, 100u, 1000u) == ISOTP_NEED_FC);

    can_frame_t fc;
    isotp_build_flow_control(&fc, ff.id, true);
    ASSERT_TRUE(fc.is_extended == true);
    ASSERT_TRUE(fc.id == 0x18DA10F1u);
    ASSERT_TRUE(fc.data[0] == 0x30u && fc.data[1] == 0x00u && fc.data[2] == 0x00u);

    can_frame_t cf1 = {
        .id = 0x18DAF110u,
        .is_extended = true,
        .dlc = 8u,
        .data = {0x21, 0x04, 0x20, 0x01, 0x18, 0x40, 0x35, 0x81} /* +7 bytes = 13 */
    };
    ASSERT_TRUE(isotp_rx_feed(&rx, &cf1, 120u, 1000u) == ISOTP_IN_PROGRESS);

    /* Interleaved frame from another ECU must be ignored without corrupting state */
    can_frame_t other = {
        .id = 0x18DAF111u,
        .is_extended = true,
        .dlc = 8u,
        .data = {0x21, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF}
    };
    ASSERT_TRUE(isotp_rx_feed(&rx, &other, 130u, 1000u) == ISOTP_IN_PROGRESS);

    can_frame_t cf2 = {
        .id = 0x18DAF110u,
        .is_extended = true,
        .dlc = 8u,
        .data = {0x22, 0x00, 0xC1, 0x00, 0x01, 0x28, 0x03, 0x01} /* +7 bytes = 20 */
    };
    ASSERT_TRUE(isotp_rx_feed(&rx, &cf2, 140u, 1000u) == ISOTP_OK);
    ASSERT_TRUE(rx.expected_len == 20u);

    obd2_dtc_t dtcs[16];
    size_t n = obd2_parse_mode03_dtcs(rx.buf, rx.expected_len, dtcs, 16u);
    ASSERT_TRUE(n == 9u);
    ASSERT_TRUE(strcmp(dtcs[0].code, "P0300") == 0);
    ASSERT_TRUE(strcmp(dtcs[1].code, "P0171") == 0);
    ASSERT_TRUE(strcmp(dtcs[2].code, "P0420") == 0);
    ASSERT_TRUE(strcmp(dtcs[3].code, "P0118") == 0);
    ASSERT_TRUE(strcmp(dtcs[4].code, "C0035") == 0);
    ASSERT_TRUE(strcmp(dtcs[5].code, "B0100") == 0);
    ASSERT_TRUE(strcmp(dtcs[6].code, "U0100") == 0);
    ASSERT_TRUE(strcmp(dtcs[7].code, "P0128") == 0);
    ASSERT_TRUE(strcmp(dtcs[8].code, "P0301") == 0);
    g_passed++;
    return 0;
}

static int test_isotp_error_cases(void) {
    isotp_rx_t rx;
    isotp_rx_reset(&rx);

    /* Sequence error */
    can_frame_t ff = {.id = 0x7E8u, .is_extended = false, .dlc = 8u, .data = {0x10, 0x0E, 1, 2, 3, 4, 5, 6}};
    ASSERT_TRUE(isotp_rx_feed(&rx, &ff, 100u, 1000u) == ISOTP_NEED_FC);
    can_frame_t bad_cf = {.id = 0x7E8u, .is_extended = false, .dlc = 8u, .data = {0x22, 7, 8, 9, 10, 11, 12, 13}};
    ASSERT_TRUE(isotp_rx_feed(&rx, &bad_cf, 120u, 1000u) == ISOTP_ERR_BAD_SEQ);

    /* Timeout error */
    ASSERT_TRUE(isotp_rx_feed(&rx, &ff, 100u, 1000u) == ISOTP_NEED_FC);
    can_frame_t late_cf = {.id = 0x7E8u, .is_extended = false, .dlc = 8u, .data = {0x21, 7, 8, 9, 10, 11, 12, 13}};
    ASSERT_TRUE(isotp_rx_feed(&rx, &late_cf, 1500u, 1000u) == ISOTP_ERR_TIMEOUT);

    /* Overflow error (length 600 > ISOTP_MAX_PAYLOAD 512) */
    can_frame_t big_ff = {.id = 0x7E8u, .is_extended = false, .dlc = 8u, .data = {0x12, 0x58, 0, 0, 0, 0, 0, 0}};
    ASSERT_TRUE(isotp_rx_feed(&rx, &big_ff, 200u, 1000u) == ISOTP_ERR_OVERFLOW);

    g_passed++;
    return 0;
}

static int test_mode01_pid_decoders(void) {
    obd2_pid_reading_t r;

    /* RPM: 0x1AF8 = 6904 / 4 = 1726.0 rpm */
    uint8_t p_rpm[] = {0x41, 0x0C, 0x1A, 0xF8};
    ASSERT_TRUE(obd2_decode_mode01_pid(p_rpm, sizeof(p_rpm), &r));
    ASSERT_NEAR(r.value, 1726.0, 0.01);

    /* Speed: 88 km/h */
    uint8_t p_spd[] = {0x41, 0x0D, 0x58};
    ASSERT_TRUE(obd2_decode_mode01_pid(p_spd, sizeof(p_spd), &r));
    ASSERT_NEAR(r.value, 88.0, 0.01);

    /* Coolant: 0x82 (130) - 40 = 90 C */
    uint8_t p_clt[] = {0x41, 0x05, 0x82};
    ASSERT_TRUE(obd2_decode_mode01_pid(p_clt, sizeof(p_clt), &r));
    ASSERT_NEAR(r.value, 90.0, 0.01);

    /* Throttle: 0x80 (128) * 100 / 255 = 50.196% */
    uint8_t p_thr[] = {0x41, 0x11, 0x80};
    ASSERT_TRUE(obd2_decode_mode01_pid(p_thr, sizeof(p_thr), &r));
    ASSERT_NEAR(r.value, 50.196, 0.05);

    /* MAP: 101 kPa */
    uint8_t p_map[] = {0x41, 0x0B, 0x65};
    ASSERT_TRUE(obd2_decode_mode01_pid(p_map, sizeof(p_map), &r));
    ASSERT_NEAR(r.value, 101.0, 0.01);

    /* STFT: 0x88 (136) -> (136 - 128) * 100 / 128 = +6.25% */
    uint8_t p_stft[] = {0x41, 0x06, 0x88};
    ASSERT_TRUE(obd2_decode_mode01_pid(p_stft, sizeof(p_stft), &r));
    ASSERT_NEAR(r.value, 6.25, 0.01);

    /* Control module voltage: 0x3778 = 14200 mV = 14.20V */
    uint8_t p_vlt[] = {0x41, 0x42, 0x37, 0x78};
    ASSERT_TRUE(obd2_decode_mode01_pid(p_vlt, sizeof(p_vlt), &r));
    ASSERT_NEAR(r.value, 14.20, 0.001);

    /* Hardware ADC VBAT divider (100k/15k): 1643mV ADC -> 12596mV (~12.6V) */
    uint32_t vbat = obd2_vbat_mv_from_adc_mv(1643u);
    ASSERT_TRUE(vbat >= 12580u && vbat <= 12610u);

    g_passed++;
    return 0;
}

static int test_elm327_at_and_mode04_safety(void) {
    mock_can_t mock = {0};
    mock.vbat_mv = 14100u;

    obd2_hal_t hal = {
        .ctx = &mock,
        .can_tx = mock_can_tx,
        .can_rx = mock_can_rx,
        .can_configure = mock_can_configure,
        .read_vbat_mv = mock_read_vbat,
        .now_ms = mock_now_ms,
    };

    elm327_t elm;
    elm327_init(&elm, &hal);

    char out[256];
    ASSERT_TRUE(elm327_handle_line(&elm, "ATZ", out, sizeof(out)) > 0);
    ASSERT_TRUE(strstr(out, "AutoScan OBD2") != NULL);

    ASSERT_TRUE(elm327_handle_line(&elm, "ATSP8", out, sizeof(out)) > 0);
    ASSERT_TRUE(strstr(out, "OK") != NULL);
    ASSERT_TRUE(mock.baudrate == 250000u && mock.is_extended == false);

    ASSERT_TRUE(elm327_handle_line(&elm, "ATSP6", out, sizeof(out)) > 0);
    ASSERT_TRUE(mock.baudrate == 500000u && mock.is_extended == false);

    ASSERT_TRUE(elm327_handle_line(&elm, "ATRV", out, sizeof(out)) > 0);
    ASSERT_TRUE(strstr(out, "14.1V") != NULL);

    /* Query RPM = 850 rpm (0x0D48 -> 3400/4 = 850) */
    can_frame_t rpm_resp = {.id = 0x7E8u, .is_extended = false, .dlc = 8u, .data = {0x04, 0x41, 0x0C, 0x0D, 0x48, 0, 0, 0}};
    mock_push_rx(&mock, &rpm_resp);
    ASSERT_TRUE(elm327_handle_line(&elm, "010C", out, sizeof(out)) > 0);
    ASSERT_TRUE(strstr(out, "41 0C 0D 48") != NULL);

    /* Attempting Mode 04 while engine is running MUST be blocked! */
    ASSERT_TRUE(elm327_handle_line(&elm, "04", out, sizeof(out)) > 0);
    ASSERT_TRUE(strstr(out, "ENGINE RUNNING") != NULL);

    /* Engine turned off (RPM = 0), but not armed via ATSAFE1 -> MUST require confirmation */
    can_frame_t rpm_zero = {.id = 0x7E8u, .is_extended = false, .dlc = 8u, .data = {0x04, 0x41, 0x0C, 0x00, 0x00, 0, 0, 0}};
    mock_push_rx(&mock, &rpm_zero);
    ASSERT_TRUE(elm327_handle_line(&elm, "010C", out, sizeof(out)) > 0);
    ASSERT_TRUE(elm327_handle_line(&elm, "04", out, sizeof(out)) > 0);
    ASSERT_TRUE(strstr(out, "ATSAFE1") != NULL);

    /* Arm KOEO safety and send Mode 04 -> Allowed, ECU replies 0x44 */
    ASSERT_TRUE(elm327_handle_line(&elm, "ATSAFE1", out, sizeof(out)) > 0);
    can_frame_t clr_resp = {.id = 0x7E8u, .is_extended = false, .dlc = 8u, .data = {0x01, 0x44, 0x55, 0x55, 0x55, 0x55, 0x55, 0x55}};
    mock_push_rx(&mock, &clr_resp);
    ASSERT_TRUE(elm327_handle_line(&elm, "04", out, sizeof(out)) > 0);
    ASSERT_TRUE(strstr(out, "44") != NULL);
    /* Must auto-disarm after one-shot clear */
    ASSERT_TRUE(elm.koeo_clear_armed == false);

    g_passed++;
    return 0;
}

int main(void) {
    if (test_isotp_single_frame() != 0) return 1;
    if (test_isotp_multiframe_reassembly_and_fc() != 0) return 1;
    if (test_isotp_error_cases() != 0) return 1;
    if (test_mode01_pid_decoders() != 0) return 1;
    if (test_elm327_at_and_mode04_safety() != 0) return 1;

    printf("ALL %d FIRMWARE CORE UNIT TEST SUITES PASSED.\n", g_passed);
    return 0;
}
