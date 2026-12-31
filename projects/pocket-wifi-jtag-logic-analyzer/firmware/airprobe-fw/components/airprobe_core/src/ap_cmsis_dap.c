#include "ap_cmsis_dap.h"
#include "ap_config.h"
#include <string.h>

static uint32_t read_u32_le(const uint8_t *p) {
    return ((uint32_t)p[0]) |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

void ap_dap_init(ap_cmsis_dap_t *dap, const ap_dap_hal_t *hal) {
    if (!dap) {
        return;
    }
    memset(dap, 0, sizeof(*dap));
    if (hal) {
        dap->hal = *hal;
    }
    dap->active_port = DAP_PORT_DISABLED;
    dap->clock_hz = 1000000U;
    dap->swd_turnaround = 1U;
}

static size_t write_info_str(uint8_t *resp, size_t cap, const char *s) {
    size_t slen = strlen(s) + 1U; /* Include NUL terminator per CMSIS-DAP spec */
    if (cap < 2U + slen || slen > 255U) {
        return 0;
    }
    resp[1] = (uint8_t)slen;
    memcpy(resp + 2, s, slen);
    return 2U + slen;
}

size_t ap_dap_execute(ap_cmsis_dap_t *dap, const uint8_t *req, size_t req_len,
                      uint8_t *resp, size_t resp_cap) {
    if (!dap || !req || !resp || req_len == 0 || resp_cap < 2U) {
        return 0;
    }

    uint8_t cmd = req[0];
    resp[0] = cmd;

    switch (cmd) {
        case ID_DAP_INFO: {
            if (req_len < 2U) {
                resp[1] = 0U;
                return 2U;
            }
            switch (req[1]) {
                case 0x01: /* Vendor */
                    return write_info_str(resp, resp_cap, "Creative Guild Open-Source");
                case 0x02: /* Product */
                    return write_info_str(resp, resp_cap, "AirProbe WiFi CMSIS-DAP");
                case 0x03: /* Serial */
                    return write_info_str(resp, resp_cap, "AP2026-0062");
                case 0x04: /* Firmware Version */
                    return write_info_str(resp, resp_cap, AP_FW_VERSION_STR);
                case 0xF0: /* Capabilities: bit0=SWD, bit1=JTAG */
                    if (resp_cap < 3U) return 0;
                    resp[1] = 1U;
                    resp[2] = 0x03U;
                    return 3U;
                case 0xFE: /* Packet Count */
                    if (resp_cap < 3U) return 0;
                    resp[1] = 1U;
                    resp[2] = 4U;
                    return 3U;
                case 0xFF: /* Packet Size (512 bytes) */
                    if (resp_cap < 4U) return 0;
                    resp[1] = 2U;
                    resp[2] = 0x00U;
                    resp[3] = 0x02U;
                    return 4U;
                default:
                    resp[1] = 0U;
                    return 2U;
            }
        }
        case ID_DAP_HOST_STATUS: {
            if (req_len >= 3U && dap->hal.set_status_led) {
                dap->hal.set_status_led(dap->hal.ctx, req[1], req[2]);
            }
            resp[1] = DAP_OK;
            return 2U;
        }
        case ID_DAP_CONNECT: {
            uint8_t port = (req_len >= 2U) ? req[1] : DAP_PORT_SWD;
            if (port == 0U || port == DAP_PORT_SWD) {
                dap->active_port = DAP_PORT_SWD;
            } else if (port == DAP_PORT_JTAG) {
                dap->active_port = DAP_PORT_JTAG;
            } else {
                dap->active_port = DAP_PORT_DISABLED;
            }
            resp[1] = dap->active_port;
            return 2U;
        }
        case ID_DAP_DISCONNECT: {
            dap->active_port = DAP_PORT_DISABLED;
            resp[1] = DAP_OK;
            return 2U;
        }
        case ID_DAP_WRITE_ABORT: {
            if (req_len < 6U) {
                resp[1] = DAP_ERROR;
                return 2U;
            }
            dap->last_abort_flags = read_u32_le(req + 2);
            resp[1] = DAP_OK;
            return 2U;
        }
        case ID_DAP_SWJ_PINS: {
            if (req_len < 7U) {
                resp[1] = 0U;
                return 2U;
            }
            uint8_t pin_state = dap->hal.swj_pins ? dap->hal.swj_pins(dap->hal.ctx, req[1], req[2]) : req[1];
            resp[1] = pin_state;
            return 2U;
        }
        case ID_DAP_SWJ_CLOCK: {
            if (req_len < 5U) {
                resp[1] = DAP_ERROR;
                return 2U;
            }
            uint32_t hz = read_u32_le(req + 1);
            if (hz == 0U || hz > 20000000U) {
                resp[1] = DAP_ERROR;
                return 2U;
            }
            dap->clock_hz = hz;
            resp[1] = DAP_OK;
            return 2U;
        }
        case ID_DAP_SWJ_SEQUENCE: {
            if (req_len < 2U) {
                resp[1] = DAP_ERROR;
                return 2U;
            }
            uint32_t bits = (req[1] == 0U) ? 256U : req[1];
            size_t needed_bytes = (bits + 7U) / 8U;
            if (req_len < 2U + needed_bytes) {
                resp[1] = DAP_ERROR;
                return 2U;
            }
            if (dap->hal.swj_sequence) {
                dap->hal.swj_sequence(dap->hal.ctx, bits, req + 2);
            }
            resp[1] = DAP_OK;
            return 2U;
        }
        case ID_DAP_SWD_CONFIGURE: {
            if (req_len < 2U) {
                resp[1] = DAP_ERROR;
                return 2U;
            }
            dap->swd_turnaround = (uint8_t)((req[1] & 0x03U) + 1U);
            dap->swd_data_phase = (req[1] & 0x04U) != 0U;
            resp[1] = DAP_OK;
            return 2U;
        }
        default:
            resp[0] = 0xFFU;
            resp[1] = DAP_ERROR;
            return 2U;
    }
}
