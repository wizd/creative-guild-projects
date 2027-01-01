#include "findtag_config.h"
#include "findtag_crypto.h"
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

/*
 * nRF52840 Hardware Abstraction Layer (HAL) Reference Implementation / Host Stub.
 * On Zephyr RTOS / nRF Connect SDK, bind these hooks to:
 *   - PWM0 on P0.06 (4.0 kHz 50% duty square wave -> Q2 + 4.7mH boost across BZ1 piezo)
 *   - GPIO P0.13 (LED_STAT), P0.11 (BTN_USER with GPIOTE PORT wake)
 *   - SAADC VDDHDIV5 / AIN0 for CR2032 voltage measurement
 *   - SoftDevice / Zephyr BT Controller bt_le_adv_start() + bt_id_reset() on 15-min epoch
 *   - NRF_POWER->DCDCEN = 1; __WFE(); System ON idle sleep (~1.5 uA)
 */

static uint16_t s_sim_vbat_mv = 2920U;

void findtag_hal_buzzer_set(uint8_t level) {
    (void)level;
    /* level 0: PWM disabled; 1: 25% duty gentle chirp; 2: 50% duty 4kHz resonant >=85dB */
}

void findtag_hal_led_set(bool on) {
    (void)on;
}

uint16_t findtag_hal_read_vbat_mv(void) {
    return s_sim_vbat_mv;
}

void findtag_hal_set_sim_vbat_mv(uint16_t mv) {
    s_sim_vbat_mv = mv;
}

void findtag_hal_ble_apply_adv(
    const uint8_t mac[FINDTAG_MAC_LEN],
    const uint8_t *adv_pdu,
    size_t adv_len,
    uint16_t interval_ms
) {
    (void)mac;
    (void)adv_pdu;
    (void)adv_len;
    (void)interval_ms;
}
