#ifndef DS18B20_H
#define DS18B20_H

#include "aquarium_hal.h"
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    float last_valid_c;
    bool valid;
    uint8_t consecutive_errors;
    uint32_t total_reads;
    uint32_t crc_errors;
    uint64_t conv_started_ms;
    bool conv_in_progress;
} ds18b20_ctx_t;

/* Compute Dallas/Maxim 1-Wire CRC-8 (polynomial x^8 + x^5 + x^4 + 1 = 0x8C reflected) */
uint8_t ds18b20_crc8(const uint8_t *data, size_t len);

/* Initialize driver context */
void ds18b20_init(ds18b20_ctx_t *ctx);

/* Start a non-blocking 12-bit temperature conversion (takes 750ms) */
aqua_err_t ds18b20_start_conversion(ds18b20_ctx_t *ctx);

/* Read scratchpad after >=750ms and decode temperature with CRC & range check */
aqua_err_t ds18b20_read_temperature(ds18b20_ctx_t *ctx, float *out_temp_c);

/* Convenience synchronous read (start + 750ms wait + read) */
aqua_err_t ds18b20_read_blocking(ds18b20_ctx_t *ctx, float *out_temp_c);

#ifdef __cplusplus
}
#endif

#endif /* DS18B20_H */
