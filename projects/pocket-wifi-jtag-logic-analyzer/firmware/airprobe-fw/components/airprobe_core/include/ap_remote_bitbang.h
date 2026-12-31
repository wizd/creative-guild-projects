#ifndef AIRPROBE_REMOTE_BITBANG_H
#define AIRPROBE_REMOTE_BITBANG_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    void (*write_jtag)(void *ctx, int tck, int tms, int tdi);
    void (*write_reset)(void *ctx, int trst, int srst);
    int  (*read_tdo)(void *ctx);
    void (*set_led)(void *ctx, int on);
    void (*swd_write_bit)(void *ctx, int bit);
    int  (*swd_read_bit)(void *ctx);
    void *ctx;
} ap_bitbang_hal_t;

typedef struct {
    ap_bitbang_hal_t hal;
    int tck;
    int tms;
    int tdi;
    int trst;
    int srst;
    int led;
    bool quit_requested;
    uint32_t cmds_processed;
} ap_bitbang_t;

void ap_bitbang_init(ap_bitbang_t *bb, const ap_bitbang_hal_t *hal);

/**
 * Process a chunk of OpenOCD remote_bitbang ASCII commands.
 * Writes any '0'/'1' TDO readback bytes into resp_out.
 * Returns number of response bytes written.
 */
size_t ap_bitbang_process(ap_bitbang_t *bb, const uint8_t *cmd_in, size_t cmd_len,
                          uint8_t *resp_out, size_t resp_cap);

/* Helper for SWD 16-bit JTAG-to-SWD switch sequence (0xE79E) */
void ap_bitbang_jtag_to_swd(ap_bitbang_t *bb);

#ifdef __cplusplus
}
#endif

#endif /* AIRPROBE_REMOTE_BITBANG_H */
