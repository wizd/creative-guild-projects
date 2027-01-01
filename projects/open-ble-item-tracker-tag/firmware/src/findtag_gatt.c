#include "findtag_gatt.h"
#include <string.h>

uint8_t findtag_cr2032_mv_to_pct(uint16_t mv) {
    /* Piecewise-linear CR2032 lithium coin cell discharge curve under pulsed BLE load */
    static const struct { uint16_t mv; uint8_t pct; } table[] = {
        { 3000U, 100U },
        { 2900U,  90U },
        { 2800U,  70U },
        { 2700U,  45U },
        { 2550U,  25U },
        { 2400U,  15U },
        { 2200U,   5U },
        { 2000U,   0U }
    };
    if (mv >= table[0].mv) return 100U;
    size_t n = sizeof(table) / sizeof(table[0]);
    if (mv <= table[n - 1].mv) return 0U;

    for (size_t i = 0; i + 1 < n; ++i) {
        if (mv <= table[i].mv && mv >= table[i + 1].mv) {
            uint32_t span_mv = (uint32_t)(table[i].mv - table[i + 1].mv);
            uint32_t span_pct = (uint32_t)(table[i].pct - table[i + 1].pct);
            uint32_t delta = (uint32_t)(mv - table[i + 1].mv);
            return (uint8_t)(table[i + 1].pct + (delta * span_pct) / span_mv);
        }
    }
    return 0U;
}

void findtag_gatt_refresh_challenge(findtag_gatt_ctx_t *ctx) {
    ctx->challenge_counter++;
    uint8_t input[12];
    for (int i = 0; i < 8; ++i) {
        input[i] = (uint8_t)((ctx->epoch >> ((7 - i) * 8)) & 0xFFU);
    }
    input[8]  = (uint8_t)((ctx->challenge_counter >> 24) & 0xFFU);
    input[9]  = (uint8_t)((ctx->challenge_counter >> 16) & 0xFFU);
    input[10] = (uint8_t)((ctx->challenge_counter >> 8) & 0xFFU);
    input[11] = (uint8_t)(ctx->challenge_counter & 0xFFU);

    uint8_t mac[32];
    findtag_hmac_sha256(ctx->epoch_key, FINDTAG_KEY_LEN, input, sizeof(input), mac);
    memcpy(ctx->challenge, mac, FINDTAG_CHALLENGE_LEN);
}

void findtag_gatt_init(
    findtag_gatt_ctx_t *ctx,
    const findtag_epoch_identity_t *id,
    uint16_t initial_vbat_mv
) {
    memset(ctx, 0, sizeof(*ctx));
    memcpy(ctx->epoch_key, id->epoch_key, FINDTAG_KEY_LEN);
    ctx->epoch = id->epoch;
    ctx->adv_mode = FINDTAG_ADV_NORMAL;
    findtag_gatt_update_battery(ctx, initial_vbat_mv);
    findtag_gatt_refresh_challenge(ctx);
}

void findtag_gatt_update_battery(findtag_gatt_ctx_t *ctx, uint16_t vbat_mv) {
    ctx->vbat_mv = vbat_mv;
    ctx->battery_pct = findtag_cr2032_mv_to_pct(vbat_mv);
    if (vbat_mv <= FINDTAG_LOW_BATT_MV || ctx->battery_pct <= FINDTAG_LOW_BATT_PCT) {
        ctx->flags |= FINDTAG_FLAG_LOW_BATTERY;
        if (ctx->adv_mode == FINDTAG_ADV_NORMAL) {
            ctx->adv_mode = FINDTAG_ADV_LOW_BATT;
        }
    } else {
        ctx->flags &= (uint8_t)~FINDTAG_FLAG_LOW_BATTERY;
        if (ctx->adv_mode == FINDTAG_ADV_LOW_BATT) {
            ctx->adv_mode = FINDTAG_ADV_NORMAL;
        }
    }
}

void findtag_gatt_sign_ctrl_cmd(
    const uint8_t epoch_key[FINDTAG_KEY_LEN],
    const uint8_t challenge[FINDTAG_CHALLENGE_LEN],
    uint8_t opcode,
    uint8_t p0,
    uint8_t p1,
    uint8_t out_cmd[FINDTAG_CTRL_CMD_LEN]
) {
    uint8_t msg[FINDTAG_CHALLENGE_LEN + 3U];
    memcpy(msg, challenge, FINDTAG_CHALLENGE_LEN);
    msg[8] = opcode;
    msg[9] = p0;
    msg[10] = p1;

    uint8_t mac[32];
    findtag_hmac_sha256(epoch_key, FINDTAG_KEY_LEN, msg, sizeof(msg), mac);

    out_cmd[0] = opcode;
    out_cmd[1] = p0;
    out_cmd[2] = p1;
    memcpy(out_cmd + 3, mac, 4U);
}

findtag_gatt_result_t findtag_gatt_handle_ctrl_write(
    findtag_gatt_ctx_t *ctx,
    const uint8_t *data,
    size_t len
) {
    if (ctx == NULL || data == NULL || len != FINDTAG_CTRL_CMD_LEN) {
        return FINDTAG_GATT_ERR_LEN;
    }

    uint8_t expected[FINDTAG_CTRL_CMD_LEN];
    findtag_gatt_sign_ctrl_cmd(ctx->epoch_key, ctx->challenge, data[0], data[1], data[2], expected);
    if (!findtag_ct_memcmp(expected + 3, data + 3, 4U)) {
        return FINDTAG_GATT_ERR_AUTH;
    }

    uint8_t opcode = data[0];
    uint8_t p0 = data[1];
    uint8_t p1 = data[2];

    switch (opcode) {
        case FINDTAG_OP_RING:
            if (p0 > 2U) return FINDTAG_GATT_ERR_PARAM;
            ctx->ring_level = p0;
            if (p0 == 0U || p1 == 0U) {
                ctx->ring_remaining_sec = 0U;
                ctx->flags &= (uint8_t)~FINDTAG_FLAG_RINGING;
            } else {
                ctx->ring_remaining_sec = p1 > FINDTAG_MAX_RING_SEC ? FINDTAG_MAX_RING_SEC : p1;
                ctx->flags |= FINDTAG_FLAG_RINGING;
            }
            break;

        case FINDTAG_OP_LED:
            if (p0 > 2U) return FINDTAG_GATT_ERR_PARAM;
            ctx->led_mode = p0;
            if (p0 == 0U || p1 == 0U) {
                ctx->led_remaining_sec = 0U;
                ctx->flags &= (uint8_t)~FINDTAG_FLAG_LED_BLINK;
            } else {
                ctx->led_remaining_sec = p1 > 120U ? 120U : p1;
                ctx->flags |= FINDTAG_FLAG_LED_BLINK;
            }
            break;

        case FINDTAG_OP_LOST_MODE:
            if (p0 > 1U) return FINDTAG_GATT_ERR_PARAM;
            if (p0 == 1U) {
                ctx->flags |= FINDTAG_FLAG_LOST_MODE;
                ctx->adv_mode = FINDTAG_ADV_LOST;
            } else {
                ctx->flags &= (uint8_t)~FINDTAG_FLAG_LOST_MODE;
                ctx->adv_mode = (ctx->flags & FINDTAG_FLAG_LOW_BATTERY)
                                    ? FINDTAG_ADV_LOW_BATT
                                    : FINDTAG_ADV_NORMAL;
            }
            break;

        case FINDTAG_OP_ADV_MODE:
            if (p0 > (uint8_t)FINDTAG_ADV_LOW_BATT) return FINDTAG_GATT_ERR_PARAM;
            ctx->adv_mode = (findtag_adv_mode_t)p0;
            break;

        default:
            return FINDTAG_GATT_ERR_OPCODE;
    }

    /* Rotate challenge nonce immediately after any accepted command (replay protection) */
    findtag_gatt_refresh_challenge(ctx);
    return FINDTAG_GATT_OK;
}

void findtag_gatt_tick_1s(findtag_gatt_ctx_t *ctx) {
    if (ctx->ring_remaining_sec > 0U) {
        ctx->ring_remaining_sec--;
        if (ctx->ring_remaining_sec == 0U) {
            ctx->ring_level = 0U;
            ctx->flags &= (uint8_t)~FINDTAG_FLAG_RINGING;
        }
    }
    if (ctx->led_remaining_sec > 0U) {
        ctx->led_remaining_sec--;
        if (ctx->led_remaining_sec == 0U) {
            ctx->led_mode = 0U;
            ctx->flags &= (uint8_t)~FINDTAG_FLAG_LED_BLINK;
        }
    }
}

size_t findtag_gatt_encode_status(const findtag_gatt_ctx_t *ctx, uint8_t out[FINDTAG_STATUS_LEN]) {
    extern uint16_t findtag_adv_interval_ms(findtag_adv_mode_t mode);
    uint16_t interval = findtag_adv_interval_ms(ctx->adv_mode);
    out[0] = FINDTAG_PROTO_VERSION;
    out[1] = ctx->flags;
    out[2] = ctx->battery_pct;
    out[3] = (uint8_t)(ctx->vbat_mv & 0xFFU);
    out[4] = (uint8_t)((ctx->vbat_mv >> 8) & 0xFFU);
    out[5] = (uint8_t)(interval & 0xFFU);
    out[6] = (uint8_t)((interval >> 8) & 0xFFU);
    out[7] = (uint8_t)(ctx->epoch & 0xFFU);
    out[8] = (uint8_t)((ctx->epoch >> 8) & 0xFFU);
    return FINDTAG_STATUS_LEN;
}
