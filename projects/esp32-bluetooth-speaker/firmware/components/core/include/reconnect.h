// SPDX-License-Identifier: MIT
// Decides when to page the last paired phone. No hardware access.
#pragma once
#include <stdbool.h>
#include <stdint.h>

#define RECONNECT_MAX_ATTEMPTS 10

typedef struct {
    bool active;
    bool in_flight; // a connection attempt has not finished yet
    uint8_t attempts;
    uint32_t next_at;
} reconnect_t;

void reconnect_start(reconnect_t *r, uint32_t now_ms); // boot or link loss
void reconnect_stop(reconnect_t *r);                   // connected, pairing or user disconnect
void reconnect_failed(reconnect_t *r, uint32_t now_ms); // attempt ended without a link
bool reconnect_due(reconnect_t *r, uint32_t now_ms);   // true once per attempt
