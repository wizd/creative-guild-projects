#include <stdio.h>
#include "pico/stdlib.h"
#include "kvm_config.h"
#include "kvm_hal.h"
#include "kvm_fsm.h"
#include "debounce.h"
#include "cdc_proto.h"
#include "oled_ui.h"

extern void kvm_hal_pico_init(void);
extern const kvm_hal_t g_kvm_hal_pico;

int main(void) {
    stdio_init_all();
    kvm_hal_pico_init();

    kvm_fsm_t fsm;
    kvm_oled_t oled;
    btn_debounce_t btn_main;
    btn_debounce_t btn_ext;

    kvm_fsm_init(&fsm, &g_kvm_hal_pico, KVM_HOST_A);
    btn_debounce_init(&btn_main, KVM_DEBOUNCE_MS, KVM_LONG_PRESS_MS);
    btn_debounce_init(&btn_ext, KVM_DEBOUNCE_MS, KVM_LONG_PRESS_MS);

    char rx_line[KVM_CDC_LINE_MAX];
    size_t rx_len = 0;
    char tx_resp[384];
    uint32_t last_ui_ms = 0;

    while (true) {
        uint32_t now = g_kvm_hal_pico.millis();

        /* 1. Poll onboard & external wired desktop remote buttons */
        btn_event_t ev_main = btn_debounce_update(&btn_main, g_kvm_hal_pico.read_btn_main(), now);
        btn_event_t ev_ext  = btn_debounce_update(&btn_ext,  g_kvm_hal_pico.read_btn_ext(),  now);

        if (ev_main == BTN_EVENT_LONG_PRESS || ev_ext == BTN_EVENT_LONG_PRESS) {
            kvm_fsm_clear_fault(&fsm, now);
        } else if (ev_main == BTN_EVENT_SHORT_PRESS || ev_ext == BTN_EVENT_SHORT_PRESS) {
            kvm_fsm_request_toggle(&fsm, now);
        }

        /* 2. Non-blocking USB-CDC command parser */
        int ch = getchar_timeout_us(0);
        while (ch != PICO_ERROR_TIMEOUT) {
            if (ch == '\n' || ch == '\r') {
                if (rx_len > 0) {
                    rx_line[rx_len] = '\0';
                    size_t n = kvm_cdc_handle_line(&fsm, rx_line, now, tx_resp, sizeof(tx_resp));
                    if (n > 0) {
                        fputs(tx_resp, stdout);
                        fflush(stdout);
                    }
                    rx_len = 0;
                }
            } else if (rx_len < sizeof(rx_line) - 1) {
                rx_line[rx_len++] = (char)ch;
            }
            ch = getchar_timeout_us(0);
        }

        /* 3. Step safe switching FSM */
        kvm_fsm_tick(&fsm, now);

        /* 4. Refresh 0.91" OLED when dirty or animating switch bar */
        if (fsm.dirty_ui || (fsm.state != KVM_STATE_IDLE && (now - last_ui_ms) >= 30u)) {
            kvm_oled_render_status(&oled, &fsm, now);
            g_kvm_hal_pico.oled_flush(oled.fb, KVM_OLED_BUF_SIZE);
            fsm.dirty_ui = false;
            last_ui_ms = now;
        }

        sleep_ms(2);
    }
    return 0;
}
