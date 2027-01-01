#ifndef FINDTAG_GATT_H
#define FINDTAG_GATT_H

#include "findtag_config.h"
#include "findtag_crypto.h"
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define FINDTAG_CHALLENGE_LEN  8U
#define FINDTAG_CTRL_CMD_LEN   7U  /* opcode(1) + p0(1) + p1(1) + hmac4(4) */
#define FINDTAG_STATUS_LEN     9U

typedef enum {
    FINDTAG_OP_RING      = 0x01, /* p0: 0=off,1=gentle,2=loud(>=85dB); p1: duration sec */
    FINDTAG_OP_LED       = 0x02, /* p0: mode(0=off,1=pulse,2=sos); p1: duration sec */
    FINDTAG_OP_LOST_MODE = 0x03, /* p0: 0=off,1=on */
    FINDTAG_OP_ADV_MODE  = 0x04  /* p0: findtag_adv_mode_t */
} findtag_ctrl_opcode_t;

typedef enum {
    FINDTAG_GATT_OK          = 0,
    FINDTAG_GATT_ERR_LEN     = -1,
    FINDTAG_GATT_ERR_AUTH    = -2,
    FINDTAG_GATT_ERR_OPCODE  = -3,
    FINDTAG_GATT_ERR_PARAM   = -4
} findtag_gatt_result_t;

typedef struct {
    uint8_t            epoch_key[FINDTAG_KEY_LEN];
    uint8_t            challenge[FINDTAG_CHALLENGE_LEN];
    uint64_t           epoch;
    uint32_t           challenge_counter;
    uint16_t           vbat_mv;
    uint8_t            battery_pct;
    uint8_t            flags;
    uint8_t            ring_level;
    uint8_t            ring_remaining_sec;
    uint8_t            led_mode;
    uint8_t            led_remaining_sec;
    findtag_adv_mode_t adv_mode;
} findtag_gatt_ctx_t;

/* Convert CR2032 cell voltage (mV) to nonlinear remaining percentage (0..100) */
uint8_t findtag_cr2032_mv_to_pct(uint16_t mv);

void findtag_gatt_init(
    findtag_gatt_ctx_t *ctx,
    const findtag_epoch_identity_t *id,
    uint16_t initial_vbat_mv
);

void findtag_gatt_update_battery(findtag_gatt_ctx_t *ctx, uint16_t vbat_mv);

void findtag_gatt_refresh_challenge(findtag_gatt_ctx_t *ctx);

/* Helper used by authorized client & tests to sign a 7-byte CTRL write command */
void findtag_gatt_sign_ctrl_cmd(
    const uint8_t epoch_key[FINDTAG_KEY_LEN],
    const uint8_t challenge[FINDTAG_CHALLENGE_LEN],
    uint8_t opcode,
    uint8_t p0,
    uint8_t p1,
    uint8_t out_cmd[FINDTAG_CTRL_CMD_LEN]
);

findtag_gatt_result_t findtag_gatt_handle_ctrl_write(
    findtag_gatt_ctx_t *ctx,
    const uint8_t *data,
    size_t len
);

/* 1-second timer tick: decrements buzzer/LED countdowns to protect CR2032 */
void findtag_gatt_tick_1s(findtag_gatt_ctx_t *ctx);

/* Serialize 9-byte GATT STATUS characteristic */
size_t findtag_gatt_encode_status(const findtag_gatt_ctx_t *ctx, uint8_t out[FINDTAG_STATUS_LEN]);

#endif /* FINDTAG_GATT_H */
