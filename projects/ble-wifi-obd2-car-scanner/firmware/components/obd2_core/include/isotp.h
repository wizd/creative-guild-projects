#ifndef AUTOSCAN_ISOTP_H
#define AUTOSCAN_ISOTP_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "can_types.h"

#ifdef __cplusplus
extern "C" {
#endif

#define ISOTP_MAX_PAYLOAD 512u
#define ISOTP_PCI_SF      0x00u
#define ISOTP_PCI_FF      0x10u
#define ISOTP_PCI_CF      0x20u
#define ISOTP_PCI_FC      0x30u

typedef enum {
    ISOTP_OK = 0,
    ISOTP_IN_PROGRESS,
    ISOTP_NEED_FC,
    ISOTP_ERR_INVALID_PCI,
    ISOTP_ERR_BAD_LENGTH,
    ISOTP_ERR_OVERFLOW,
    ISOTP_ERR_BAD_SEQ,
    ISOTP_ERR_TIMEOUT,
    ISOTP_ERR_UNEXPECTED_FRAME
} isotp_status_t;

typedef struct {
    bool active;
    bool is_extended;
    uint32_t rx_can_id;
    uint16_t expected_len;
    uint16_t received_len;
    uint8_t next_seq;
    uint32_t last_rx_ms;
    uint8_t buf[ISOTP_MAX_PAYLOAD];
} isotp_rx_t;

void isotp_rx_reset(isotp_rx_t *rx);

/**
 * Feed one incoming CAN frame into the ISO 15765-2 reassembly state machine.
 * Returns:
 *   - ISOTP_OK: complete payload available in rx->buf[0..rx->expected_len-1]
 *   - ISOTP_NEED_FC: First Frame received; caller should transmit Flow Control (CTS)
 *   - ISOTP_IN_PROGRESS: Consecutive Frame accepted; more frames expected
 *   - ISOTP_ERR_*: protocol error (state is reset automatically)
 */
isotp_status_t isotp_rx_feed(isotp_rx_t *rx, const can_frame_t *frame, uint32_t now_ms, uint32_t timeout_ms);

/**
 * Build a Single Frame ISO-TP CAN request (payload length 1..7 bytes, 0x55/0x00 padded to 8 bytes).
 */
bool isotp_build_single_frame(
    can_frame_t *out,
    uint32_t tx_id,
    bool is_extended,
    const uint8_t *payload,
    size_t len
);

/**
 * Build a Flow Control (Continue-To-Send, BS=0, STmin=0) frame in response to a First Frame.
 */
void isotp_build_flow_control(can_frame_t *out, uint32_t resp_id, bool is_extended);

#ifdef __cplusplus
}
#endif

#endif /* AUTOSCAN_ISOTP_H */
