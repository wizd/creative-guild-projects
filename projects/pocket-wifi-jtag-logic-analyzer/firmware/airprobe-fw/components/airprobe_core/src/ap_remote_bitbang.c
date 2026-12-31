#include "ap_remote_bitbang.h"
#include <string.h>

void ap_bitbang_init(ap_bitbang_t *bb, const ap_bitbang_hal_t *hal) {
    if (!bb) {
        return;
    }
    memset(bb, 0, sizeof(*bb));
    if (hal) {
        bb->hal = *hal;
    }
}

size_t ap_bitbang_process(ap_bitbang_t *bb, const uint8_t *cmd_in, size_t cmd_len,
                          uint8_t *resp_out, size_t resp_cap) {
    if (!bb || !cmd_in) {
        return 0;
    }
    size_t resp_len = 0;

    for (size_t i = 0; i < cmd_len; i++) {
        uint8_t c = cmd_in[i];
        bb->cmds_processed++;

        /* '0'..'7': bit2=TCK, bit1=TMS, bit0=TDI (OpenOCD remote_bitbang spec) */
        if (c >= '0' && c <= '7') {
            int val = (int)(c - '0');
            bb->tck = (val >> 2) & 1;
            bb->tms = (val >> 1) & 1;
            bb->tdi = val & 1;
            if (bb->hal.write_jtag) {
                bb->hal.write_jtag(bb->hal.ctx, bb->tck, bb->tms, bb->tdi);
            }
            continue;
        }

        switch (c) {
            case 'r': /* trst=0, srst=0 */
            case 's': /* trst=0, srst=1 */
            case 't': /* trst=1, srst=0 */
            case 'u': /* trst=1, srst=1 */ {
                int v = (int)(c - 'r');
                bb->trst = (v >> 1) & 1;
                bb->srst = v & 1;
                if (bb->hal.write_reset) {
                    bb->hal.write_reset(bb->hal.ctx, bb->trst, bb->srst);
                }
                break;
            }
            case 'R': /* Sample TDO -> reply '0' or '1' */ {
                int tdo = bb->hal.read_tdo ? (bb->hal.read_tdo(bb->hal.ctx) ? 1 : 0) : 0;
                if (resp_out && resp_len < resp_cap) {
                    resp_out[resp_len++] = (uint8_t)('0' + tdo);
                }
                break;
            }
            case 'B': /* Blink LED ON */
                bb->led = 1;
                if (bb->hal.set_led) {
                    bb->hal.set_led(bb->hal.ctx, 1);
                }
                break;
            case 'b': /* Blink LED OFF */
                bb->led = 0;
                if (bb->hal.set_led) {
                    bb->hal.set_led(bb->hal.ctx, 0);
                }
                break;
            case 'Q': /* Quit session */
                bb->quit_requested = true;
                break;
            default:
                /* Ignore whitespace or unknown commands per OpenOCD tolerance */
                break;
        }
    }
    return resp_len;
}

void ap_bitbang_jtag_to_swd(ap_bitbang_t *bb) {
    if (!bb || !bb->hal.swd_write_bit) {
        return;
    }
    /* ARM CoreSight JTAG-to-SWD switch: >=50 clocks HIGH, 0xE79E LSB-first, >=50 clocks HIGH, 2 idle LOW */
    for (int i = 0; i < 52; i++) {
        bb->hal.swd_write_bit(bb->hal.ctx, 1);
    }
    const uint16_t seq = 0xE79EU;
    for (int i = 0; i < 16; i++) {
        bb->hal.swd_write_bit(bb->hal.ctx, (seq >> i) & 1U);
    }
    for (int i = 0; i < 52; i++) {
        bb->hal.swd_write_bit(bb->hal.ctx, 1);
    }
    bb->hal.swd_write_bit(bb->hal.ctx, 0);
    bb->hal.swd_write_bit(bb->hal.ctx, 0);
}
