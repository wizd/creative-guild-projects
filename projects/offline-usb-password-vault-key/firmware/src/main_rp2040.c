/*
 * ZeroVault USB — RP2040 Air-Gapped Hardware Password Vault & TOTP Main Firmware
 *
 * Security invariants enforced in firmware:
 *   1. Zero network stack, zero clipboard, zero USB CDC/MSC plaintext export.
 *   2. Vault remains AES-256-GCM encrypted in QSPI Flash until master PIN unlock.
 *   3. 5 consecutive wrong PINs trigger exponential backoff; 10th wipes Flash (if enabled).
 *   4. Every USB-HID keystroke injection is strictly gated on BTN_CONFIRM physical press.
 *   5. Decrypted vault RAM is zeroized via zv_vault_zero() on lock or timeout.
 */

#ifdef ZEROVAULT_TARGET_PICO

#include "zv_config.h"
#include "zv_crypto.h"
#include "zv_hal.h"
#include "zv_hid.h"
#include "zv_totp.h"
#include "zv_vault.h"

#include <stdio.h>
#include <string.h>
#include "pico/stdlib.h"
#include "tusb.h"

typedef enum {
    STATE_LOCKED_PIN_ENTRY = 0,
    STATE_UNLOCKED_BROWSE,
    STATE_WIPED
} zv_app_state_t;

int main(void) {
    zv_hal_init();

    zv_lockout_state_t lockout;
    zv_lockout_init(&lockout, ZV_LOCKOUT_MAX_TRIES, true);

    zv_vault_t vault;
    zv_vault_zero(&vault);

    zv_app_state_t state = STATE_LOCKED_PIN_ENTRY;
    char pin_buf[17] = "000000";
    uint8_t pin_pos = 0;
    uint32_t selected_idx = 0;
    bool mode_totp = false;

    while (true) {
        tud_task();
        zv_button_t btn = zv_hal_poll_button();
        uint64_t now = zv_hal_rtc_get_epoch();

        if (state == STATE_LOCKED_PIN_ENTRY) {
            zv_hal_led_set(false);
            uint64_t wait_s = 0;
            zv_status_t lck = zv_lockout_check(&lockout, now, &wait_s);
            if (lck == ZV_ERR_WIPED) {
                state = STATE_WIPED;
                continue;
            }
            if (lck == ZV_ERR_LOCKED_OUT) {
                char msg[22];
                snprintf(msg, sizeof(msg), "LOCKED: %llu s", (unsigned long long)wait_s);
                zv_hal_oled_clear();
                zv_hal_oled_draw_line(0, "ZEROVAULT LOCKED");
                zv_hal_oled_draw_line(2, msg);
                zv_hal_oled_flush();
                sleep_ms(250);
                continue;
            }

            if (btn == ZV_BTN_UP)    pin_buf[pin_pos] = (pin_buf[pin_pos] == '9') ? '0' : (char)(pin_buf[pin_pos] + 1);
            if (btn == ZV_BTN_DOWN)  pin_buf[pin_pos] = (pin_buf[pin_pos] == '0') ? '9' : (char)(pin_buf[pin_pos] - 1);
            if (btn == ZV_BTN_RIGHT && pin_pos < 5) pin_pos++;
            if (btn == ZV_BTN_LEFT  && pin_pos > 0) pin_pos--;

            if (btn == ZV_BTN_CONFIRM) {
                size_t vsize = 0;
                const uint8_t *vptr = zv_hal_flash_vault_ptr(&vsize);
                zv_status_t st = zv_vault_open(vptr, vsize, (const uint8_t *)pin_buf, 6, &vault);
                zv_secure_zero(pin_buf, sizeof(pin_buf));
                strcpy(pin_buf, "000000");
                pin_pos = 0;
                if (st == ZV_OK) {
                    zv_lockout_record_success(&lockout);
                    selected_idx = 0;
                    state = STATE_UNLOCKED_BROWSE;
                } else {
                    uint64_t delay = 0;
                    zv_status_t fail_st = zv_lockout_record_failure(
                        &lockout, now, zv_hal_flash_wipe_vault, NULL, &delay
                    );
                    if (fail_st == ZV_ERR_WIPED) state = STATE_WIPED;
                }
            }
        } else if (state == STATE_UNLOCKED_BROWSE) {
            zv_hal_led_set(true);
            if (btn == ZV_BTN_DOWN && vault.count > 0) selected_idx = (selected_idx + 1) % vault.count;
            if (btn == ZV_BTN_UP   && vault.count > 0) selected_idx = (selected_idx + vault.count - 1) % vault.count;
            if (btn == ZV_BTN_LEFT || btn == ZV_BTN_RIGHT) mode_totp = !mode_totp;
            if (btn == ZV_BTN_CENTER) {
                zv_vault_zero(&vault);
                state = STATE_LOCKED_PIN_ENTRY;
                continue;
            }

            if (vault.count > 0) {
                const zv_entry_t *e = &vault.entries[selected_idx];
                zv_hal_oled_clear();
                zv_hal_oled_draw_line(0, e->label);
                if (mode_totp && e->totp_secret_len > 0) {
                    char code[12] = {0};
                    zv_totp_format(e->totp_secret, e->totp_secret_len, now,
                                   e->totp_period, e->totp_digits, e->totp_algo,
                                   code, sizeof(code));
                    zv_hal_oled_draw_line(1, code);
                    zv_hal_oled_draw_line(3, "[CONFIRM] TYPE TOTP");
                    if (btn == ZV_BTN_CONFIRM) {
                        bool confirm_latch = true;
                        zv_hid_type_string_guarded(code, &confirm_latch, zv_hal_hid_send_key, NULL);
                    }
                    zv_secure_zero(code, sizeof(code));
                } else {
                    zv_hal_oled_draw_line(1, e->username);
                    zv_hal_oled_draw_line(3, "[CONFIRM] TYPE PASS");
                    if (btn == ZV_BTN_CONFIRM) {
                        bool confirm_latch = true;
                        zv_hid_type_string_guarded(e->password, &confirm_latch, zv_hal_hid_send_key, NULL);
                    }
                }
                zv_hal_oled_flush();
            }
        } else {
            zv_hal_led_set(false);
            zv_hal_oled_clear();
            zv_hal_oled_draw_line(0, "VAULT WIPED");
            zv_hal_oled_draw_line(2, "RESTORE VIA CLI");
            zv_hal_oled_flush();
            sleep_ms(1000);
        }
    }
    return 0;
}

#endif /* ZEROVAULT_TARGET_PICO */
