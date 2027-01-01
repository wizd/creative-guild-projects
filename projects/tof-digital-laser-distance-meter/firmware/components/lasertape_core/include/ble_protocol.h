#ifndef LASERTAPE_BLE_PROTOCOL_H
#define LASERTAPE_BLE_PROTOCOL_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "lasertape_types.h"

#ifdef __cplusplus
extern "C" {
#endif

#define LT_BLE_FRAME_SIZE 16U
#define LT_BLE_MAGIC_0    0x4CU /* 'L' */
#define LT_BLE_MAGIC_1    0x54U /* 'T' */

/* Custom 128-bit UUIDs mirrored in software/lasertape-sketch/src/protocol.ts */
#define LT_BLE_SERVICE_UUID      "6e400001-b5a3-f393-e0a9-e50e24dcca9e"
#define LT_BLE_CMD_CHAR_UUID     "6e400002-b5a3-f393-e0a9-e50e24dcca9e"
#define LT_BLE_NOTIFY_CHAR_UUID  "6e400003-b5a3-f393-e0a9-e50e24dcca9e"

/** CRC-8/SMBUS (poly 0x07, init 0x00). */
uint8_t lt_crc8_smbus(const uint8_t *data, size_t len);

/** Encode measurement frame into 16-byte little-endian BLE notification payload. */
bool lt_ble_encode_frame(const lt_measurement_frame_t *frame, uint8_t out_buf[LT_BLE_FRAME_SIZE]);

/** Decode and verify CRC-8 of a 16-byte BLE payload. */
bool lt_ble_decode_frame(const uint8_t buf[LT_BLE_FRAME_SIZE], lt_measurement_frame_t *out_frame);

/** Format a newline-terminated JSON string for USB-C WebSerial output. Returns bytes written (excl. NUL) or 0 on overflow. */
size_t lt_serial_format_json(const lt_measurement_frame_t *frame, char *out_str, size_t max_len);

#ifdef __cplusplus
}
#endif

#endif /* LASERTAPE_BLE_PROTOCOL_H */
