#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "kvm_config.h"
#include "kvm_hal.h"
#include "kvm_fsm.h"
#include "debounce.h"
#include "cdc_proto.h"
#include "oled_ui.h"

typedef struct {
    kvm_host_t mux_sel;
    bool mux_oe;
    bool hub_reset;
    bool vbus_en;
    bool led_a;
    bool led_b;
    bool led_fault;
    bool oc_fault;
    bool btn_main;
    bool btn_ext;
    uint32_t now_ms;
    uint32_t oled_flushes;
    uint32_t mux_sel_while_oe_enabled_violations;
    uint32_t mux_sel_while_vbus_enabled_violations;
} mock_hw_t;

extern mock_hw_t g_mock_hw;
extern const kvm_hal_t g_mock_hal;
extern void mock_hw_reset(void);

static int g_passed = 0;

#define RUN_TEST(fn) do { \
    mock_hw_reset(); \
    fn(); \
    g_passed++; \
    printf("[PASS] %s\n", #fn); \
} while (0)

static void test_fsm_safe_switch_sequence_and_zero_hot_switch_violations(void) {
    kvm_fsm_t fsm;
    kvm_fsm_init(&fsm, &g_mock_hal, KVM_HOST_A);

    assert(fsm.state == KVM_STATE_IDLE);
    assert(fsm.active_host == KVM_HOST_A);
    assert(g_mock_hw.vbus_en == true);
    assert(g_mock_hw.mux_oe == true);
    assert(g_mock_hw.hub_reset == false);
    assert(g_mock_hw.led_a == true && g_mock_hw.led_b == false);

    /* Request switch to Host B at t=100 */
    assert(kvm_fsm_request_switch(&fsm, KVM_HOST_B, 100) == true);
    assert(fsm.state == KVM_STATE_DISCONNECT_VBUS);
    assert(g_mock_hw.vbus_en == false);
    assert(g_mock_hw.hub_reset == true);
    /* Re-entrant request while busy must be rejected */
    assert(kvm_fsm_request_switch(&fsm, KVM_HOST_A, 110) == false);

    /* Before vbus_off_ms (80ms) expires, remain in DISCONNECT_VBUS */
    kvm_fsm_tick(&fsm, 179);
    assert(fsm.state == KVM_STATE_DISCONNECT_VBUS);
    assert(g_mock_hw.mux_oe == true);

    /* At t=180, enter ISOLATE_MUX (mux OE goes Hi-Z) */
    kvm_fsm_tick(&fsm, 180);
    assert(fsm.state == KVM_STATE_ISOLATE_MUX);
    assert(g_mock_hw.mux_oe == false);
    assert(g_mock_hw.mux_sel == KVM_HOST_A);

    /* At t=300 (+120ms discharge), switch mux_sel safely while OE=off & VBUS=off */
    kvm_fsm_tick(&fsm, 300);
    assert(fsm.state == KVM_STATE_SWITCH_SELECT);
    assert(g_mock_hw.mux_sel == KVM_HOST_B);
    assert(g_mock_hw.mux_oe == false);
    assert(g_mock_hw.vbus_en == false);

    /* At t=340 (+40ms settle), release hub reset & enable mux OE & VBUS */
    kvm_fsm_tick(&fsm, 340);
    assert(fsm.state == KVM_STATE_REENUMERATE);
    assert(g_mock_hw.hub_reset == false);
    assert(g_mock_hw.mux_oe == true);
    assert(g_mock_hw.vbus_en == true);

    /* At t=400 (+60ms reenum), return to IDLE on Host B */
    kvm_fsm_tick(&fsm, 400);
    assert(fsm.state == KVM_STATE_IDLE);
    assert(fsm.active_host == KVM_HOST_B);
    assert(fsm.stats.total_switches == 1);
    assert(fsm.stats.switches_to_b == 1);
    assert(fsm.stats.switches_to_a == 0);
    assert(g_mock_hw.led_a == false && g_mock_hw.led_b == true);

    /* Zero break-before-make safety violations */
    assert(g_mock_hw.mux_sel_while_oe_enabled_violations == 0);
    assert(g_mock_hw.mux_sel_while_vbus_enabled_violations == 0);
}

static void test_fsm_overcurrent_fault_latch_and_recovery(void) {
    kvm_fsm_t fsm;
    kvm_fsm_init(&fsm, &g_mock_hal, KVM_HOST_A);

    g_mock_hw.oc_fault = true;
    kvm_fsm_tick(&fsm, 50);
    assert(fsm.state == KVM_STATE_FAULT);
    assert(g_mock_hw.vbus_en == false);
    assert(g_mock_hw.mux_oe == false);
    assert(g_mock_hw.led_fault == true);
    assert(fsm.stats.fault_count == 1);

    /* Switching and clearing while fault physically active must fail */
    assert(kvm_fsm_request_toggle(&fsm, 60) == false);
    assert(kvm_fsm_clear_fault(&fsm, 60) == false);

    /* Clear physical fault, then reset succeeds */
    g_mock_hw.oc_fault = false;
    assert(kvm_fsm_clear_fault(&fsm, 100) == true);
    assert(fsm.state == KVM_STATE_IDLE);
    assert(g_mock_hw.vbus_en == true);
    assert(g_mock_hw.led_fault == false);
}

static void test_debounce_glitch_rejection_short_and_long_press(void) {
    btn_debounce_t btn;
    btn_debounce_init(&btn, 25, 1500);

    /* 10ms bounce spikes must produce NO event */
    assert(btn_debounce_update(&btn, true, 10) == BTN_EVENT_NONE);
    assert(btn_debounce_update(&btn, false, 20) == BTN_EVENT_NONE);
    assert(btn_debounce_update(&btn, true, 25) == BTN_EVENT_NONE);
    assert(btn_debounce_update(&btn, false, 35) == BTN_EVENT_NONE);

    /* Clean short press: press at 100, stable at 125, release at 200, stable at 225 */
    assert(btn_debounce_update(&btn, true, 100) == BTN_EVENT_NONE);
    assert(btn_debounce_update(&btn, true, 125) == BTN_EVENT_NONE);
    assert(btn_debounce_update(&btn, false, 200) == BTN_EVENT_NONE);
    assert(btn_debounce_update(&btn, false, 225) == BTN_EVENT_SHORT_PRESS);

    /* Clean long press: press at 500, stable at 525, long event at 2025, release emits NONE */
    assert(btn_debounce_update(&btn, true, 500) == BTN_EVENT_NONE);
    assert(btn_debounce_update(&btn, true, 525) == BTN_EVENT_NONE);
    assert(btn_debounce_update(&btn, true, 2024) == BTN_EVENT_NONE);
    assert(btn_debounce_update(&btn, true, 2025) == BTN_EVENT_LONG_PRESS);
    assert(btn_debounce_update(&btn, false, 2100) == BTN_EVENT_NONE);
    assert(btn_debounce_update(&btn, false, 2130) == BTN_EVENT_NONE);
}

static void test_cdc_protocol_commands_and_sanitization(void) {
    kvm_fsm_t fsm;
    kvm_fsm_init(&fsm, &g_mock_hal, KVM_HOST_A);
    char resp[384];

    assert(kvm_cdc_handle_line(&fsm, "PING\r\n", 10, resp, sizeof(resp)) > 0);
    assert(strcmp(resp, "OK PONG\n") == 0);

    assert(kvm_cdc_handle_line(&fsm, "ALIAS A MacBook Pro\"\\\n", 20, resp, sizeof(resp)) > 0);
    assert(strcmp(resp, "OK ALIAS A MacBook Pro\n") == 0);

    assert(kvm_cdc_handle_line(&fsm, "ALIAS B Gaming PC", 25, resp, sizeof(resp)) > 0);
    assert(strcmp(resp, "OK ALIAS B Gaming PC\n") == 0);

    assert(kvm_cdc_handle_line(&fsm, "TIMING 50 100 30 50", 30, resp, sizeof(resp)) > 0);
    assert(strcmp(resp, "OK TIMING 50 100 30 50\n") == 0);

    /* Out-of-range timing rejected */
    assert(kvm_cdc_handle_line(&fsm, "TIMING 5 100 30 50", 35, resp, sizeof(resp)) > 0);
    assert(strcmp(resp, "ERR RANGE\n") == 0);

    /* Switch toggle + busy rejection */
    assert(kvm_cdc_handle_line(&fsm, "SWITCH TOGGLE", 100, resp, sizeof(resp)) > 0);
    assert(strcmp(resp, "OK SWITCHING B\n") == 0);
    assert(kvm_cdc_handle_line(&fsm, "SWITCH A", 110, resp, sizeof(resp)) > 0);
    assert(strcmp(resp, "ERR BUSY\n") == 0);

    /* Advance custom timing (50 + 100 + 30 + 50 = 230ms) */
    kvm_fsm_tick(&fsm, 150);
    kvm_fsm_tick(&fsm, 250);
    kvm_fsm_tick(&fsm, 280);
    kvm_fsm_tick(&fsm, 330);

    assert(kvm_cdc_handle_line(&fsm, "STATUS", 400, resp, sizeof(resp)) > 0);
    assert(strstr(resp, "\"host\":\"B\"") != NULL);
    assert(strstr(resp, "\"aliasA\":\"MacBook Pro\"") != NULL);
    assert(strstr(resp, "\"aliasB\":\"Gaming PC\"") != NULL);
    assert(strstr(resp, "\"switches\":1") != NULL);

    /* Unknown command */
    assert(kvm_cdc_handle_line(&fsm, "DROP TABLE;", 410, resp, sizeof(resp)) > 0);
    assert(strcmp(resp, "ERR UNKNOWN_CMD\n") == 0);
}

static void test_oled_framebuffer_rendering(void) {
    kvm_fsm_t fsm;
    kvm_oled_t oled;
    kvm_fsm_init(&fsm, &g_mock_hal, KVM_HOST_A);

    kvm_oled_render_status(&oled, &fsm, 0);
    int lit_idle = 0;
    for (size_t i = 0; i < KVM_OLED_BUF_SIZE; ++i) {
        for (int b = 0; b < 8; ++b) {
            if (oled.fb[i] & (1u << b)) lit_idle++;
        }
    }
    assert(lit_idle > 150); /* Divider + Host header + alias + ready text */

    /* Progress bar during switching */
    kvm_fsm_request_toggle(&fsm, 100);
    kvm_fsm_tick(&fsm, 180);
    kvm_oled_render_status(&oled, &fsm, 240);
    assert(kvm_fsm_progress_pct(&fsm, 240) > 40);
    /* Border pixel of progress bar must be lit */
    assert(kvm_oled_get_pixel(&oled, 4, 24) == true);
    assert(kvm_oled_get_pixel(&oled, 123, 30) == true);
}

int main(void) {
    RUN_TEST(test_fsm_safe_switch_sequence_and_zero_hot_switch_violations);
    RUN_TEST(test_fsm_overcurrent_fault_latch_and_recovery);
    RUN_TEST(test_debounce_glitch_rejection_short_and_long_press);
    RUN_TEST(test_cdc_protocol_commands_and_sanitization);
    RUN_TEST(test_oled_framebuffer_rendering);
    printf("All %d firmware unit tests passed!\n", g_passed);
    return 0;
}
