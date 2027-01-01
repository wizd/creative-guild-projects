#include "elm327.h"
#include "isotp.h"
#include "obd2_dtc.h"
#include "obd2_pid.h"

#include <ctype.h>
#include <stdio.h>
#include <string.h>

static void normalize_cmd(const char *src, char *dst, size_t cap) {
    size_t n = 0u;
    if (!src || cap == 0u) {
        return;
    }
    for (size_t i = 0u; src[i] != '\0' && n + 1u < cap; ++i) {
        unsigned char c = (unsigned char)src[i];
        if (isspace(c)) {
            continue;
        }
        dst[n++] = (char)toupper(c);
    }
    dst[n] = '\0';
}

static int hex_val(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

static bool parse_hex_bytes(const char *hex, uint8_t *out, size_t max_len, size_t *out_len) {
    size_t slen = strlen(hex);
    if (slen == 0u || (slen % 2u) != 0u || (slen / 2u) > max_len) {
        return false;
    }
    size_t count = slen / 2u;
    for (size_t i = 0u; i < count; ++i) {
        int hi = hex_val(hex[i * 2u]);
        int lo = hex_val(hex[i * 2u + 1u]);
        if (hi < 0 || lo < 0) {
            return false;
        }
        out[i] = (uint8_t)((hi << 4) | lo);
    }
    *out_len = count;
    return true;
}

static void protocol_params(obd2_can_protocol_t proto, uint32_t *baud, bool *is_ext, uint32_t *tx_id) {
    switch (proto) {
        case OBD2_PROTO_ISO15765_29B_500K:
            *baud = 500000u; *is_ext = true;  *tx_id = OBD2_CAN_29B_FUNC_REQ; break;
        case OBD2_PROTO_ISO15765_11B_250K:
            *baud = 250000u; *is_ext = false; *tx_id = OBD2_CAN_11B_FUNC_REQ; break;
        case OBD2_PROTO_ISO15765_29B_250K:
            *baud = 250000u; *is_ext = true;  *tx_id = OBD2_CAN_29B_FUNC_REQ; break;
        case OBD2_PROTO_ISO15765_11B_500K:
        case OBD2_PROTO_AUTO:
        default:
            *baud = 500000u; *is_ext = false; *tx_id = OBD2_CAN_11B_FUNC_REQ; break;
    }
}

static const char *protocol_name(obd2_can_protocol_t proto) {
    switch (proto) {
        case OBD2_PROTO_ISO15765_11B_500K: return "ISO 15765-4 (CAN 11/500)";
        case OBD2_PROTO_ISO15765_29B_500K: return "ISO 15765-4 (CAN 29/500)";
        case OBD2_PROTO_ISO15765_11B_250K: return "ISO 15765-4 (CAN 11/250)";
        case OBD2_PROTO_ISO15765_29B_250K: return "ISO 15765-4 (CAN 29/250)";
        case OBD2_PROTO_AUTO:
        default:                           return "AUTO, ISO 15765-4 (CAN 11/500)";
    }
}

static size_t write_reply(const elm327_t *elm, const char *body, char *out, size_t cap) {
    const char *eol = elm->linefeeds ? "\r\n" : "\r";
    int n = snprintf(out, cap, "%s%s>", body, eol);
    if (n < 0) return 0u;
    return (size_t)n >= cap ? cap - 1u : (size_t)n;
}

void elm327_init(elm327_t *elm, const obd2_hal_t *hal) {
    if (!elm) return;
    memset(elm, 0, sizeof(*elm));
    if (hal) {
        elm->hal = *hal;
    }
    elm->protocol = OBD2_PROTO_ISO15765_11B_500K;
    elm->echo = true;
    elm->linefeeds = false;
    elm->spaces = true;
    elm->headers = false;
    elm->koeo_clear_armed = false;
}

static bool perform_obd_exchange(
    elm327_t *elm,
    const uint8_t *req,
    size_t req_len,
    uint8_t *resp_out,
    size_t *resp_len_out,
    uint32_t *resp_id_out
) {
    if (!elm->hal.can_tx || !elm->hal.can_rx) {
        return false;
    }
    uint32_t baud = 500000u;
    bool is_ext = false;
    uint32_t tx_id = OBD2_CAN_11B_FUNC_REQ;
    protocol_params(elm->protocol, &baud, &is_ext, &tx_id);

    can_frame_t tx_frame;
    if (!isotp_build_single_frame(&tx_frame, tx_id, is_ext, req, req_len)) {
        return false;
    }
    if (!elm->hal.can_tx(elm->hal.ctx, &tx_frame, 100u)) {
        return false;
    }

    isotp_rx_t rx;
    isotp_rx_reset(&rx);
    uint32_t start_ms = elm->hal.now_ms ? elm->hal.now_ms(elm->hal.ctx) : 0u;

    for (int attempt = 0; attempt < 64; ++attempt) {
        can_frame_t frame;
        if (!elm->hal.can_rx(elm->hal.ctx, &frame, 200u)) {
            break;
        }
        if (frame.is_extended != is_ext || !obd2_is_valid_response_id(frame.id, is_ext)) {
            continue;
        }
        uint32_t now_ms = elm->hal.now_ms ? elm->hal.now_ms(elm->hal.ctx) : (start_ms + (uint32_t)attempt * 10u);
        isotp_status_t st = isotp_rx_feed(&rx, &frame, now_ms, 1000u);
        if (st == ISOTP_NEED_FC) {
            can_frame_t fc;
            isotp_build_flow_control(&fc, frame.id, is_ext);
            (void)elm->hal.can_tx(elm->hal.ctx, &fc, 50u);
            continue;
        }
        if (st == ISOTP_OK) {
            memcpy(resp_out, rx.buf, rx.expected_len);
            *resp_len_out = rx.expected_len;
            if (resp_id_out) {
                *resp_id_out = rx.rx_can_id;
            }
            return true;
        }
        if (st != ISOTP_IN_PROGRESS) {
            return false;
        }
    }
    return false;
}

size_t elm327_handle_line(elm327_t *elm, const char *line, char *out_buf, size_t out_cap) {
    if (!elm || !out_buf || out_cap < 8u) {
        return 0u;
    }

    char cmd[64];
    normalize_cmd(line, cmd, sizeof(cmd));
    if (cmd[0] == '\0') {
        return write_reply(elm, "?", out_buf, out_cap);
    }

    /* AT Commands */
    if (strncmp(cmd, "AT", 2) == 0) {
        const char *sub = cmd + 2;
        if (strcmp(sub, "Z") == 0) {
            obd2_hal_t saved_hal = elm->hal;
            elm327_init(elm, &saved_hal);
            return write_reply(elm, "AutoScan OBD2 v1.0 (ELM327 v1.5)", out_buf, out_cap);
        }
        if (strcmp(sub, "I") == 0) {
            return write_reply(elm, "ELM327 v1.5", out_buf, out_cap);
        }
        if (strcmp(sub, "@1") == 0) {
            return write_reply(elm, "AutoScan OBD2 Open-Source Scanner", out_buf, out_cap);
        }
        if (strcmp(sub, "E0") == 0) { elm->echo = false; return write_reply(elm, "OK", out_buf, out_cap); }
        if (strcmp(sub, "E1") == 0) { elm->echo = true;  return write_reply(elm, "OK", out_buf, out_cap); }
        if (strcmp(sub, "L0") == 0) { elm->linefeeds = false; return write_reply(elm, "OK", out_buf, out_cap); }
        if (strcmp(sub, "L1") == 0) { elm->linefeeds = true;  return write_reply(elm, "OK", out_buf, out_cap); }
        if (strcmp(sub, "S0") == 0) { elm->spaces = false; return write_reply(elm, "OK", out_buf, out_cap); }
        if (strcmp(sub, "S1") == 0) { elm->spaces = true;  return write_reply(elm, "OK", out_buf, out_cap); }
        if (strcmp(sub, "H0") == 0) { elm->headers = false; return write_reply(elm, "OK", out_buf, out_cap); }
        if (strcmp(sub, "H1") == 0) { elm->headers = true;  return write_reply(elm, "OK", out_buf, out_cap); }
        if (strcmp(sub, "SAFE1") == 0) { elm->koeo_clear_armed = true;  return write_reply(elm, "OK KOEO ARMED", out_buf, out_cap); }
        if (strcmp(sub, "SAFE0") == 0) { elm->koeo_clear_armed = false; return write_reply(elm, "OK", out_buf, out_cap); }
        if (strcmp(sub, "DP") == 0) {
            return write_reply(elm, protocol_name(elm->protocol), out_buf, out_cap);
        }
        if (strcmp(sub, "DPN") == 0) {
            char buf[8];
            snprintf(buf, sizeof(buf), "%s%d", elm->protocol == OBD2_PROTO_AUTO ? "A" : "", (int)elm->protocol);
            return write_reply(elm, buf, out_buf, out_cap);
        }
        if (strcmp(sub, "RV") == 0) {
            uint32_t mv = elm->hal.read_vbat_mv ? elm->hal.read_vbat_mv(elm->hal.ctx) : 12600u;
            char vbuf[16];
            snprintf(vbuf, sizeof(vbuf), "%.1fV", (double)mv / 1000.0);
            return write_reply(elm, vbuf, out_buf, out_cap);
        }
        if (strncmp(sub, "SP", 2) == 0 && sub[2] != '\0' && sub[3] == '\0') {
            int p = sub[2] - '0';
            if (p == 0 || (p >= 6 && p <= 9)) {
                elm->protocol = (obd2_can_protocol_t)p;
                uint32_t baud = 500000u;
                bool is_ext = false;
                uint32_t tx_id = OBD2_CAN_11B_FUNC_REQ;
                protocol_params(elm->protocol, &baud, &is_ext, &tx_id);
                if (elm->hal.can_configure) {
                    (void)elm->hal.can_configure(elm->hal.ctx, baud, is_ext);
                }
                return write_reply(elm, "OK", out_buf, out_cap);
            }
            return write_reply(elm, "?", out_buf, out_cap);
        }
        return write_reply(elm, "?", out_buf, out_cap);
    }

    /* Hex OBD-II Service Request (Mode 01 / 03 / 04) */
    uint8_t req[7];
    size_t req_len = 0u;
    if (!parse_hex_bytes(cmd, req, sizeof(req), &req_len)) {
        return write_reply(elm, "?", out_buf, out_cap);
    }

    /* Mode 04 safety guard: enforce Ignition ON, Engine OFF (KOEO) */
    if (req[0] == 0x04u) {
        obd2_clear_safety_t safe = obd2_check_mode04_safety(elm->last_rpm, elm->last_speed_kmh, elm->koeo_clear_armed);
        if (safe == OBD2_ERR_SAFETY_ENGINE_RUNNING) {
            return write_reply(elm, "ERR: ENGINE RUNNING (KOEO REQUIRED)", out_buf, out_cap);
        }
        if (safe == OBD2_ERR_SAFETY_VEHICLE_MOVING) {
            return write_reply(elm, "ERR: VEHICLE MOVING (STOP ENGINE)", out_buf, out_cap);
        }
        if (safe == OBD2_ERR_SAFETY_NOT_CONFIRMED) {
            return write_reply(elm, "ERR: SEND ATSAFE1 AFTER ENGINE OFF", out_buf, out_cap);
        }
        /* One-shot arming: disarm immediately after clear attempt */
        elm->koeo_clear_armed = false;
    }

    uint8_t resp[ISOTP_MAX_PAYLOAD];
    size_t resp_len = 0u;
    uint32_t resp_id = 0u;
    if (!perform_obd_exchange(elm, req, req_len, resp, &resp_len, &resp_id)) {
        return write_reply(elm, "NO DATA", out_buf, out_cap);
    }

    /* Cache RPM and Speed for Mode 04 safety interlock */
    if (resp_len >= 3u && resp[0] == 0x41u) {
        obd2_pid_reading_t reading;
        if (obd2_decode_mode01_pid(resp, resp_len, &reading) && reading.valid) {
            if (reading.pid == PID_ENGINE_RPM) {
                elm->last_rpm = reading.value;
            } else if (reading.pid == PID_VEHICLE_SPEED) {
                elm->last_speed_kmh = reading.value;
            }
        }
    }

    /* Format response hex string */
    char hex_buf[ISOTP_MAX_PAYLOAD * 3u + 32u];
    size_t pos = 0u;
    if (elm->headers) {
        int hn = snprintf(hex_buf + pos, sizeof(hex_buf) - pos,
                          resp_id > 0x7FFu ? "%08X%s" : "%03X%s",
                          (unsigned)resp_id, elm->spaces ? " " : "");
        if (hn > 0) pos += (size_t)hn;
    }
    for (size_t i = 0u; i < resp_len && pos + 4u < sizeof(hex_buf); ++i) {
        int bn = snprintf(hex_buf + pos, sizeof(hex_buf) - pos, "%02X%s",
                          (unsigned)resp[i], (elm->spaces && i + 1u < resp_len) ? " " : "");
        if (bn > 0) pos += (size_t)bn;
    }
    hex_buf[pos] = '\0';
    return write_reply(elm, hex_buf, out_buf, out_cap);
}
