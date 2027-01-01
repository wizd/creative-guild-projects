#ifndef FINDTAG_ADV_H
#define FINDTAG_ADV_H

#include "findtag_config.h"
#include "findtag_crypto.h"
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct {
    uint8_t  version;
    uint8_t  flags;
    uint8_t  battery_pct;
    int8_t   tx_power_dbm;
    uint16_t epoch_lo16;
    uint8_t  tag_token[FINDTAG_TAG_TOKEN_LEN];
    uint8_t  auth_tag[2];
} findtag_adv_frame_t;

/* Pack FindTag BLE legacy advertising payload (26 bytes <= 31-byte BLE limit). Returns byte length or 0 on error. */
size_t findtag_adv_pack(
    const findtag_epoch_identity_t *id,
    uint8_t flags,
    uint8_t battery_pct,
    int8_t tx_power_dbm,
    uint8_t *out_buf,
    size_t out_cap
);

/* Unpack raw BLE advertising payload into structured frame. Optionally verifies 2-byte auth tag if epoch_key != NULL. */
bool findtag_adv_unpack(
    const uint8_t *buf,
    size_t len,
    findtag_adv_frame_t *out_frame,
    const uint8_t *optional_epoch_key
);

/* Map advertising mode to millisecond interval */
uint16_t findtag_adv_interval_ms(findtag_adv_mode_t mode);

/* Estimate CR2032 battery longevity (days) given adv interval and battery capacity (mAh) */
double findtag_estimate_battery_days(uint16_t interval_ms, double capacity_mah);

#endif /* FINDTAG_ADV_H */
