#include "ap_uart_bridge.h"
#include <string.h>

void ap_ring_init(ap_ring_t *r, uint8_t *storage, size_t cap) {
    if (!r) {
        return;
    }
    r->buf = storage;
    r->cap = cap;
    r->head = 0;
    r->tail = 0;
    r->count = 0;
    r->overflow_drops = 0;
}

size_t ap_ring_push(ap_ring_t *r, const uint8_t *data, size_t len) {
    if (!r || !r->buf || !data || r->cap == 0) {
        return 0;
    }
    size_t written = 0;
    for (size_t i = 0; i < len; i++) {
        if (r->count == r->cap) {
            r->overflow_drops++;
            continue;
        }
        r->buf[r->head] = data[i];
        r->head = (r->head + 1U) % r->cap;
        r->count++;
        written++;
    }
    return written;
}

size_t ap_ring_pop(ap_ring_t *r, uint8_t *out, size_t max_len) {
    if (!r || !r->buf || !out || r->cap == 0) {
        return 0;
    }
    size_t n = (r->count < max_len) ? r->count : max_len;
    for (size_t i = 0; i < n; i++) {
        out[i] = r->buf[r->tail];
        r->tail = (r->tail + 1U) % r->cap;
        r->count--;
    }
    return n;
}

size_t ap_ring_used(const ap_ring_t *r) {
    return r ? r->count : 0;
}

bool ap_uart_bridge_init_ch(ap_uart_bridge_t *br, uint8_t idx,
                            uint8_t *rx_buf, size_t rx_cap,
                            uint8_t *tx_buf, size_t tx_cap,
                            uint32_t baud_rate) {
    if (!br || idx >= AP_UART_CHANNELS || !rx_buf || !tx_buf || rx_cap == 0 || tx_cap == 0) {
        return false;
    }
    ap_uart_channel_t *c = &br->ch[idx];
    ap_ring_init(&c->rx_ring, rx_buf, rx_cap);
    ap_ring_init(&c->tx_ring, tx_buf, tx_cap);
    c->baud_rate = baud_rate;
    c->data_bits = 8;
    c->parity = 0;
    c->stop_bits = 1;
    c->enabled = true;
    return true;
}

bool ap_uart_bridge_set_baud(ap_uart_bridge_t *br, uint8_t idx, uint32_t baud_rate) {
    if (!br || idx >= AP_UART_CHANNELS || baud_rate < 300U || baud_rate > 4000000U) {
        return false;
    }
    br->ch[idx].baud_rate = baud_rate;
    return true;
}

size_t ap_uart_bridge_rx_from_hw(ap_uart_bridge_t *br, uint8_t idx, const uint8_t *data, size_t len) {
    if (!br || idx >= AP_UART_CHANNELS || !br->ch[idx].enabled) return 0;
    return ap_ring_push(&br->ch[idx].rx_ring, data, len);
}

size_t ap_uart_bridge_rx_to_net(ap_uart_bridge_t *br, uint8_t idx, uint8_t *out, size_t max_len) {
    if (!br || idx >= AP_UART_CHANNELS || !br->ch[idx].enabled) return 0;
    return ap_ring_pop(&br->ch[idx].rx_ring, out, max_len);
}

size_t ap_uart_bridge_tx_from_net(ap_uart_bridge_t *br, uint8_t idx, const uint8_t *data, size_t len) {
    if (!br || idx >= AP_UART_CHANNELS || !br->ch[idx].enabled) return 0;
    return ap_ring_push(&br->ch[idx].tx_ring, data, len);
}

size_t ap_uart_bridge_tx_to_hw(ap_uart_bridge_t *br, uint8_t idx, uint8_t *out, size_t max_len) {
    if (!br || idx >= AP_UART_CHANNELS || !br->ch[idx].enabled) return 0;
    return ap_ring_pop(&br->ch[idx].tx_ring, out, max_len);
}
