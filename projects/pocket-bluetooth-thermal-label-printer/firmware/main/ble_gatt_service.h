#ifndef LABELSNP_BLE_GATT_SERVICE_H
#define LABELSNP_BLE_GATT_SERVICE_H

#include <stddef.h>
#include <stdint.h>
#include "safety_fsm.h"

/* Standard Nordic UART Service (NUS) + LabelSnap BT Print Service UUIDs
 * Shared with Web Studio (software/labelsnap-designer/src/lib/transport.ts)
 */
#define LABELSNP_BLE_DEVICE_NAME    "LabelSnap-BT-086"
#define LABELSNP_NUS_SERVICE_UUID   "6e400001-b5a3-f393-e0a9-e50e24dcca9e"
#define LABELSNP_NUS_RX_CHAR_UUID   "6e400002-b5a3-f393-e0a9-e50e24dcca9e"
#define LABELSNP_NUS_TX_CHAR_UUID   "6e400003-b5a3-f393-e0a9-e50e24dcca9e"

typedef void (*ble_rx_handler_t)(const uint8_t *data, size_t len);

void ble_gatt_service_start(ble_rx_handler_t on_rx);
void ble_gatt_notify_status(ls_safety_state_t state, int16_t temp_cx10, uint16_t vbat_mv);

#endif /* LABELSNP_BLE_GATT_SERVICE_H */
