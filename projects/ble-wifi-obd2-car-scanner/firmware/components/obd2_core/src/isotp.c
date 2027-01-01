#include "isotp.h"
#include <string.h>

void isotp_rx_reset(isotp_rx_t *rx) {
    if (!rx) {
        return;
    }
    memset(rx, 0, sizeof(*rx));
}

isotp_status_t isotp_rx_feed(isotp_rx_t *rx, const can_frame_t *frame, uint32_t now_ms, uint32_t timeout_ms) {
    if (!rx || !frame || frame->dlc < 2u || frame->dlc > 8u) {
        if (rx) {
            isotp_rx_reset(rx);
        }
        return ISOTP_ERR_BAD_LENGTH;
    }

    if (rx->active && timeout_ms > 0u && (now_ms - rx->last_rx_ms) > timeout_ms) {
        isotp_rx_reset(rx);
        return ISOTP_ERR_TIMEOUT;
    }

    uint8_t pci_type = (uint8_t)(frame->data[0] & 0xF0u);

    if (pci_type == ISOTP_PCI_SF) {
        uint8_t sf_len = (uint8_t)(frame->data[0] & 0x0Fu);
        if (sf_len == 0u || sf_len > 7u || (uint8_t)(sf_len + 1u) > frame->dlc) {
            isotp_rx_reset(rx);
            return ISOTP_ERR_BAD_LENGTH;
        }
        isotp_rx_reset(rx);
        rx->rx_can_id = frame->id;
        rx->is_extended = frame->is_extended;
        rx->expected_len = sf_len;
        rx->received_len = sf_len;
        rx->last_rx_ms = now_ms;
        memcpy(rx->buf, &frame->data[1], sf_len);
        return ISOTP_OK;
    }

    if (pci_type == ISOTP_PCI_FF) {
        if (frame->dlc < 8u) {
            isotp_rx_reset(rx);
            return ISOTP_ERR_BAD_LENGTH;
        }
        uint16_t total_len = (uint16_t)(((uint16_t)(frame->data[0] & 0x0Fu) << 8) | frame->data[1]);
        if (total_len < 8u) {
            isotp_rx_reset(rx);
            return ISOTP_ERR_BAD_LENGTH;
        }
        if (total_len > ISOTP_MAX_PAYLOAD) {
            isotp_rx_reset(rx);
            return ISOTP_ERR_OVERFLOW;
        }
        isotp_rx_reset(rx);
        rx->active = true;
        rx->rx_can_id = frame->id;
        rx->is_extended = frame->is_extended;
        rx->expected_len = total_len;
        rx->received_len = 6u;
        rx->next_seq = 1u;
        rx->last_rx_ms = now_ms;
        memcpy(rx->buf, &frame->data[2], 6u);
        return ISOTP_NEED_FC;
    }

    if (pci_type == ISOTP_PCI_CF) {
        if (!rx->active) {
            return ISOTP_ERR_UNEXPECTED_FRAME;
        }
        if (frame->id != rx->rx_can_id || frame->is_extended != rx->is_extended) {
            return ISOTP_IN_PROGRESS; /* Ignore interleaved frame from another ECU */
        }
        uint8_t seq = (uint8_t)(frame->data[0] & 0x0Fu);
        if (seq != rx->next_seq) {
            isotp_rx_reset(rx);
            return ISOTP_ERR_BAD_SEQ;
        }
        uint16_t remaining = (uint16_t)(rx->expected_len - rx->received_len);
        uint16_t avail = (uint16_t)(frame->dlc - 1u);
        uint16_t copy_len = remaining < avail ? remaining : avail;
        if ((uint32_t)rx->received_len + copy_len > ISOTP_MAX_PAYLOAD) {
            isotp_rx_reset(rx);
            return ISOTP_ERR_OVERFLOW;
        }
        memcpy(&rx->buf[rx->received_len], &frame->data[1], copy_len);
        rx->received_len = (uint16_t)(rx->received_len + copy_len);
        rx->next_seq = (uint8_t)((rx->next_seq + 1u) & 0x0Fu);
        rx->last_rx_ms = now_ms;

        if (rx->received_len >= rx->expected_len) {
            rx->active = false;
            return ISOTP_OK;
        }
        return ISOTP_IN_PROGRESS;
    }

    isotp_rx_reset(rx);
    return ISOTP_ERR_INVALID_PCI;
}

bool isotp_build_single_frame(
    can_frame_t *out,
    uint32_t tx_id,
    bool is_extended,
    const uint8_t *payload,
    size_t len
) {
    if (!out || !payload || len == 0u || len > 7u) {
        return false;
    }
    memset(out, 0, sizeof(*out));
    out->id = tx_id;
    out->is_extended = is_extended;
    out->dlc = 8u;
    out->data[0] = (uint8_t)(ISOTP_PCI_SF | (len & 0x0Fu));
    memcpy(&out->data[1], payload, len);
    for (size_t i = len + 1u; i < 8u; ++i) {
        out->data[i] = 0x55u; /* ISO 15765-4 recommended padding */
    }
    return true;
}

void isotp_build_flow_control(can_frame_t *out, uint32_t resp_id, bool is_extended) {
    if (!out) {
        return;
    }
    memset(out, 0, sizeof(*out));
    if (!is_extended) {
        /* 11-bit physical response 0x7E8..0x7EF maps back to physical request 0x7E0..0x7E7 */
        out->id = (resp_id >= OBD2_CAN_11B_RESP_MIN && resp_id <= OBD2_CAN_11B_RESP_MAX)
                      ? (resp_id - 8u)
                      : OBD2_CAN_11B_PHYS_REQ;
    } else {
        /* 29-bit physical response 0x18DAF1xx maps back to 0x18DAxxF1 */
        uint8_t ecu_addr = (uint8_t)(resp_id & 0xFFu);
        out->id = 0x18DA00F1u | ((uint32_t)ecu_addr << 8);
    }
    out->is_extended = is_extended;
    out->dlc = 8u;
    out->data[0] = 0x30u; /* Flow Control: Continue To Send (CTS) */
    out->data[1] = 0x00u; /* Block Size = 0 (unlimited) */
    out->data[2] = 0x00u; /* STmin = 0 ms */
    for (size_t i = 3u; i < 8u; ++i) {
        out->data[i] = 0x55u;
    }
}
