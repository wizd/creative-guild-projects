#ifndef AIRPROBE_UART_BRIDGE_H
#define AIRPROBE_UART_BRIDGE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define AP_UART_CHANNELS 2U

typedef struct {
    uint8_t *buf;
    size_t cap;
    size_t head;
    size_t tail;
    size_t count;
    uint32_t overflow_drops;
} ap_ring_t;

typedef struct {
    ap_ring_t rx_ring;  /* Target UART RX -> WiFi TCP/WS client */
    ap_ring_t tx_ring;  /* WiFi TCP/WS client -> Target UART TX */
    uint32_t baud_rate;
    uint8_t data_bits;
    uint8_t parity;     /* 0=None, 1=Odd, 2=Even */
    uint8_t stop_bits;  /* 1 or 2 */
    bool enabled;
} ap_uart_channel_t;

typedef struct {
    ap_uart_channel_t ch[AP_UART_CHANNELS];
} ap_uart_bridge_t;

void ap_ring_init(ap_ring_t *r, uint8_t *storage, size_t cap);
size_t ap_ring_push(ap_ring_t *r, const uint8_t *data, size_t len);
size_t ap_ring_pop(ap_ring_t *r, uint8_t *out, size_t max_len);
size_t ap_ring_used(const ap_ring_t *r);

bool ap_uart_bridge_init_ch(ap_uart_bridge_t *br, uint8_t idx,
                            uint8_t *rx_buf, size_t rx_cap,
                            uint8_t *tx_buf, size_t tx_cap,
                            uint32_t baud_rate);
bool ap_uart_bridge_set_baud(ap_uart_bridge_t *br, uint8_t idx, uint32_t baud_rate);
size_t ap_uart_bridge_rx_from_hw(ap_uart_bridge_t *br, uint8_t idx, const uint8_t *data, size_t len);
size_t ap_uart_bridge_rx_to_net(ap_uart_bridge_t *br, uint8_t idx, uint8_t *out, size_t max_len);
size_t ap_uart_bridge_tx_from_net(ap_uart_bridge_t *br, uint8_t idx, const uint8_t *data, size_t len);
size_t ap_uart_bridge_tx_to_hw(ap_uart_bridge_t *br, uint8_t idx, uint8_t *out, size_t max_len);

#ifdef __cplusplus
}
#endif

#endif /* AIRPROBE_UART_BRIDGE_H */
