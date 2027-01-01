#ifndef AQUAGUARD_SHT40_H
#define AQUAGUARD_SHT40_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define AG_SHT40_I2C_ADDR          0x44U
#define AG_SHT40_CMD_MEAS_HIGH     0xFDU
#define AG_SHT40_CMD_SOFT_RESET    0x94U

typedef struct {
    int32_t temp_mc;       /* milli-degrees Celsius */
    int32_t humidity_mrh;  /* milli-percent RH (0..100000) */
} ag_sht40_reading_t;

uint8_t ag_sht40_crc8(const uint8_t *data, size_t len);
bool ag_sht40_parse_frame(const uint8_t frame[6], ag_sht40_reading_t *out);
bool ag_sht40_update_freeze_latch(int32_t temp_mc, bool prev_freeze, int32_t trigger_mc, int32_t clear_mc);

#ifdef __cplusplus
}
#endif

#endif /* AQUAGUARD_SHT40_H */
