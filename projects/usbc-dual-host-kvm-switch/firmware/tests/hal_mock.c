#include "kvm_hal.h"
#include <string.h>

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
    /* Sequence audit log to verify safe break-before-make switching order */
    uint32_t mux_sel_while_oe_enabled_violations;
    uint32_t mux_sel_while_vbus_enabled_violations;
} mock_hw_t;

mock_hw_t g_mock_hw;

void mock_hw_reset(void) {
    memset(&g_mock_hw, 0, sizeof(g_mock_hw));
    g_mock_hw.mux_sel = KVM_HOST_A;
}

static void mock_set_mux_select(kvm_host_t host) {
    if (host != g_mock_hw.mux_sel) {
        if (g_mock_hw.mux_oe) {
            g_mock_hw.mux_sel_while_oe_enabled_violations++;
        }
        if (g_mock_hw.vbus_en) {
            g_mock_hw.mux_sel_while_vbus_enabled_violations++;
        }
    }
    g_mock_hw.mux_sel = host;
}

static void mock_set_mux_oe(bool enabled) {
    g_mock_hw.mux_oe = enabled;
}

static void mock_set_hub_reset(bool in_reset) {
    g_mock_hw.hub_reset = in_reset;
}

static void mock_set_vbus_enable(bool enabled) {
    g_mock_hw.vbus_en = enabled;
}

static void mock_set_leds(bool host_a, bool host_b, bool fault) {
    g_mock_hw.led_a = host_a;
    g_mock_hw.led_b = host_b;
    g_mock_hw.led_fault = fault;
}

static bool mock_read_oc_fault(void) {
    return g_mock_hw.oc_fault;
}

static bool mock_read_btn_main(void) {
    return g_mock_hw.btn_main;
}

static bool mock_read_btn_ext(void) {
    return g_mock_hw.btn_ext;
}

static uint32_t mock_millis(void) {
    return g_mock_hw.now_ms;
}

static void mock_oled_flush(const uint8_t *fb, uint16_t len) {
    (void)fb;
    (void)len;
    g_mock_hw.oled_flushes++;
}

const kvm_hal_t g_mock_hal = {
    .set_mux_select = mock_set_mux_select,
    .set_mux_oe = mock_set_mux_oe,
    .set_hub_reset = mock_set_hub_reset,
    .set_vbus_enable = mock_set_vbus_enable,
    .set_leds = mock_set_leds,
    .read_oc_fault = mock_read_oc_fault,
    .read_btn_main = mock_read_btn_main,
    .read_btn_ext = mock_read_btn_ext,
    .millis = mock_millis,
    .oled_flush = mock_oled_flush,
};
