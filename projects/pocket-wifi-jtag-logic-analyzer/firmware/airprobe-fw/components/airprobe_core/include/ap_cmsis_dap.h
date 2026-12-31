#ifndef AIRPROBE_CMSIS_DAP_H
#define AIRPROBE_CMSIS_DAP_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Standard CMSIS-DAP v2 Command IDs */
#define ID_DAP_INFO             0x00U
#define ID_DAP_HOST_STATUS      0x01U
#define ID_DAP_CONNECT          0x02U
#define ID_DAP_DISCONNECT       0x03U
#define ID_DAP_WRITE_ABORT      0x08U
#define ID_DAP_SWJ_PINS         0x10U
#define ID_DAP_SWJ_CLOCK        0x11U
#define ID_DAP_SWJ_SEQUENCE     0x12U
#define ID_DAP_SWD_CONFIGURE    0x13U

#define DAP_OK                  0x00U
#define DAP_ERROR               0xFFU

#define DAP_PORT_DISABLED       0U
#define DAP_PORT_SWD            1U
#define DAP_PORT_JTAG           2U

typedef struct {
    void (*swj_sequence)(void *ctx, uint32_t bit_count, const uint8_t *data);
    uint8_t (*swj_pins)(void *ctx, uint8_t output, uint8_t select);
    void (*set_status_led)(void *ctx, uint8_t type, uint8_t status);
    void *ctx;
} ap_dap_hal_t;

typedef struct {
    ap_dap_hal_t hal;
    uint8_t active_port;
    uint32_t clock_hz;
    uint8_t swd_turnaround;
    bool swd_data_phase;
    uint32_t last_abort_flags;
} ap_cmsis_dap_t;

void ap_dap_init(ap_cmsis_dap_t *dap, const ap_dap_hal_t *hal);

/**
 * Execute one CMSIS-DAP command packet and write response packet into resp.
 * Returns response length in bytes (0 if invalid buffer).
 */
size_t ap_dap_execute(ap_cmsis_dap_t *dap, const uint8_t *req, size_t req_len,
                      uint8_t *resp, size_t resp_cap);

#ifdef __cplusplus
}
#endif

#endif /* AIRPROBE_CMSIS_DAP_H */
