#include "findtag_adv.h"
#include "findtag_config.h"
#include "findtag_crypto.h"
#include "findtag_gatt.h"
#include "findtag_rssi.h"
#include <stdio.h>

extern void findtag_hal_buzzer_set(uint8_t level);
extern void findtag_hal_led_set(bool on);
extern uint16_t findtag_hal_read_vbat_mv(void);
extern void findtag_hal_ble_apply_adv(
    const uint8_t mac[FINDTAG_MAC_LEN],
    const uint8_t *adv_pdu,
    size_t adv_len,
    uint16_t interval_ms
);

int main(void) {
    /* NOTE: Demo ephemeral key generated at runtime or provisioned via SWD UICR; never use static production keys! */
    uint8_t demo_key[FINDTAG_KEY_LEN];
    for (size_t i = 0; i < FINDTAG_KEY_LEN; ++i) {
        demo_key[i] = (uint8_t)(0xA0U + i);
    }

    uint64_t epoch = 1998600U; /* Example 15-min UTC slot */
    findtag_epoch_identity_t id;
    findtag_derive_epoch_identity(demo_key, epoch, &id);

    findtag_gatt_ctx_t gatt;
    findtag_gatt_init(&gatt, &id, findtag_hal_read_vbat_mv());

    uint8_t adv_pdu[FINDTAG_MAX_ADV_LEN];
    size_t adv_len = findtag_adv_pack(&id, gatt.flags, gatt.battery_pct, FINDTAG_DEFAULT_TX_PWR, adv_pdu, sizeof(adv_pdu));
    uint16_t interval_ms = findtag_adv_interval_ms(gatt.adv_mode);

    findtag_hal_ble_apply_adv(id.mac, adv_pdu, adv_len, interval_ms);
    findtag_hal_buzzer_set(gatt.ring_level);
    findtag_hal_led_set((gatt.flags & FINDTAG_FLAG_LED_BLINK) != 0U);

    printf("FindTag BLE nRF52840 Firmware Simulation\n");
    printf("  Epoch: %llu | Rotating MAC: %02X:%02X:%02X:%02X:%02X:%02X\n",
           (unsigned long long)id.epoch,
           id.mac[0], id.mac[1], id.mac[2], id.mac[3], id.mac[4], id.mac[5]);
    printf("  Adv PDU: %zu bytes (<=31B) | Interval: %u ms | Battery: %u%% (%u mV) | Est. CR2032 life: %.0f days\n",
           adv_len, interval_ms, gatt.battery_pct, gatt.vbat_mv,
           findtag_estimate_battery_days(interval_ms, 225.0));
    return 0;
}
