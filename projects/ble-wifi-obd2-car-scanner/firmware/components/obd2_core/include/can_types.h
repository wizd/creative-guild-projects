#ifndef AUTOSCAN_CAN_TYPES_H
#define AUTOSCAN_CAN_TYPES_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    OBD2_PROTO_AUTO = 0,
    OBD2_PROTO_ISO15765_11B_500K = 6, /* ELM327 ATSP6 */
    OBD2_PROTO_ISO15765_29B_500K = 7, /* ELM327 ATSP7 */
    OBD2_PROTO_ISO15765_11B_250K = 8, /* ELM327 ATSP8 */
    OBD2_PROTO_ISO15765_29B_250K = 9  /* ELM327 ATSP9 */
} obd2_can_protocol_t;

typedef struct {
    uint32_t id;
    bool is_extended;
    uint8_t dlc;
    uint8_t data[8];
} can_frame_t;

typedef struct {
    void *ctx;
    bool (*can_tx)(void *ctx, const can_frame_t *frame, uint32_t timeout_ms);
    bool (*can_rx)(void *ctx, can_frame_t *frame, uint32_t timeout_ms);
    bool (*can_configure)(void *ctx, uint32_t baudrate, bool is_extended);
    uint32_t (*read_vbat_mv)(void *ctx);
    uint32_t (*now_ms)(void *ctx);
} obd2_hal_t;

/* ISO 15765-4 Standard OBD-II CAN Identifiers */
#define OBD2_CAN_11B_FUNC_REQ   0x7DFu
#define OBD2_CAN_11B_PHYS_REQ   0x7E0u
#define OBD2_CAN_11B_RESP_MIN   0x7E8u
#define OBD2_CAN_11B_RESP_MAX   0x7EFu

#define OBD2_CAN_29B_FUNC_REQ   0x18DB33F1u
#define OBD2_CAN_29B_PHYS_REQ   0x18DA10F1u
#define OBD2_CAN_29B_RESP_MASK  0x1FFFFF00u
#define OBD2_CAN_29B_RESP_BASE  0x18DAF100u

static inline bool obd2_is_valid_response_id(uint32_t can_id, bool is_extended) {
    if (!is_extended) {
        return (can_id >= OBD2_CAN_11B_RESP_MIN && can_id <= OBD2_CAN_11B_RESP_MAX);
    }
    return ((can_id & OBD2_CAN_29B_RESP_MASK) == OBD2_CAN_29B_RESP_BASE);
}

#ifdef __cplusplus
}
#endif

#endif /* AUTOSCAN_CAN_TYPES_H */
