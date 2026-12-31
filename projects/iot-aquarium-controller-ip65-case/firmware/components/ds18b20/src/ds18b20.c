#include "ds18b20.h"
#include <string.h>

#define DS18B20_CMD_SKIP_ROM        0xCCU
#define DS18B20_CMD_CONVERT_T       0x44U
#define DS18B20_CMD_READ_SCRATCHPAD 0xBEU
#define DS18B20_POR_RAW             0x0550 /* +85.0 C power-on reset sentinel */
#define DS18B20_MIN_VALID_C         (-10.0f)
#define DS18B20_MAX_VALID_C         (80.0f)

uint8_t ds18b20_crc8(const uint8_t *data, size_t len)
{
    uint8_t crc = 0;
    for (size_t i = 0; i < len; ++i) {
        uint8_t in = data[i];
        for (int b = 0; b < 8; ++b) {
            uint8_t mix = (crc ^ in) & 0x01U;
            crc >>= 1;
            if (mix) {
                crc ^= 0x8CU;
            }
            in >>= 1;
        }
    }
    return crc;
}

void ds18b20_init(ds18b20_ctx_t *ctx)
{
    if (ctx == NULL) {
        return;
    }
    memset(ctx, 0, sizeof(*ctx));
}

aqua_err_t ds18b20_start_conversion(ds18b20_ctx_t *ctx)
{
    if (ctx == NULL) {
        return AQUA_ERR_INVALID_ARG;
    }
    if (!aqua_hal_ow_reset()) {
        if (ctx->consecutive_errors < 255U) {
            ctx->consecutive_errors++;
        }
        if (ctx->consecutive_errors >= 3U) {
            ctx->valid = false;
        }
        ctx->conv_in_progress = false;
        return AQUA_ERR_NO_DEVICE;
    }
    aqua_hal_ow_write_byte(DS18B20_CMD_SKIP_ROM);
    aqua_hal_ow_write_byte(DS18B20_CMD_CONVERT_T);
    ctx->conv_started_ms = aqua_hal_uptime_ms();
    ctx->conv_in_progress = true;
    return AQUA_OK;
}

aqua_err_t ds18b20_read_temperature(ds18b20_ctx_t *ctx, float *out_temp_c)
{
    if (ctx == NULL || out_temp_c == NULL) {
        return AQUA_ERR_INVALID_ARG;
    }
    ctx->total_reads++;
    ctx->conv_in_progress = false;

    if (!aqua_hal_ow_reset()) {
        if (ctx->consecutive_errors < 255U) {
            ctx->consecutive_errors++;
        }
        if (ctx->consecutive_errors >= 3U) {
            ctx->valid = false;
        }
        return AQUA_ERR_NO_DEVICE;
    }

    aqua_hal_ow_write_byte(DS18B20_CMD_SKIP_ROM);
    aqua_hal_ow_write_byte(DS18B20_CMD_READ_SCRATCHPAD);

    uint8_t sp[9];
    for (int i = 0; i < 9; ++i) {
        sp[i] = aqua_hal_ow_read_byte();
    }

    /* Check all-0xFF (open bus) or all-0x00 (shorted bus) */
    bool all_ff = true;
    bool all_00 = true;
    for (int i = 0; i < 9; ++i) {
        if (sp[i] != 0xFFU) {
            all_ff = false;
        }
        if (sp[i] != 0x00U) {
            all_00 = false;
        }
    }
    if (all_ff || all_00) {
        if (ctx->consecutive_errors < 255U) {
            ctx->consecutive_errors++;
        }
        if (ctx->consecutive_errors >= 3U) {
            ctx->valid = false;
        }
        return AQUA_ERR_NO_DEVICE;
    }

    uint8_t expected_crc = ds18b20_crc8(sp, 8);
    if (expected_crc != sp[8]) {
        ctx->crc_errors++;
        if (ctx->consecutive_errors < 255U) {
            ctx->consecutive_errors++;
        }
        if (ctx->consecutive_errors >= 3U) {
            ctx->valid = false;
        }
        return AQUA_ERR_CRC;
    }

    int16_t raw = (int16_t)(((uint16_t)sp[1] << 8) | sp[0]);
    if (raw == DS18B20_POR_RAW) {
        /* 85.0C power-on reset reading indicates conversion did not complete */
        if (ctx->consecutive_errors < 255U) {
            ctx->consecutive_errors++;
        }
        if (ctx->consecutive_errors >= 3U) {
            ctx->valid = false;
        }
        return AQUA_ERR_HW;
    }

    float temp_c = (float)raw / 16.0f;
    if (temp_c < DS18B20_MIN_VALID_C || temp_c > DS18B20_MAX_VALID_C) {
        if (ctx->consecutive_errors < 255U) {
            ctx->consecutive_errors++;
        }
        if (ctx->consecutive_errors >= 3U) {
            ctx->valid = false;
        }
        return AQUA_ERR_HW;
    }

    ctx->last_valid_c = temp_c;
    ctx->valid = true;
    ctx->consecutive_errors = 0;
    *out_temp_c = temp_c;
    return AQUA_OK;
}

aqua_err_t ds18b20_read_blocking(ds18b20_ctx_t *ctx, float *out_temp_c)
{
    aqua_err_t err = ds18b20_start_conversion(ctx);
    if (err != AQUA_OK) {
        return err;
    }
    aqua_hal_delay_ms(750U);
    return ds18b20_read_temperature(ctx, out_temp_c);
}
