// SPDX-License-Identifier: MIT
#include "reconnect.h"

#include <stddef.h>

static const uint16_t BACKOFF_S[] = {2, 3, 5, 10, 15, 30};
#define BACKOFF_LEN (sizeof(BACKOFF_S) / sizeof(BACKOFF_S[0]))

static bool reached(uint32_t now_ms, uint32_t at)
{
    return (int32_t)(now_ms - at) >= 0;
}

void reconnect_start(reconnect_t *r, uint32_t now_ms)
{
    *r = (reconnect_t){.active = true, .next_at = now_ms + 500};
}

void reconnect_stop(reconnect_t *r)
{
    *r = (reconnect_t){0};
}

void reconnect_failed(reconnect_t *r, uint32_t now_ms)
{
    if (!r->active) {
        return;
    }
    r->in_flight = false;
    if (r->attempts >= RECONNECT_MAX_ATTEMPTS) {
        r->active = false; // still connectable, the phone can call us
        return;
    }
    size_t i = r->attempts ? r->attempts - 1u : 0;
    r->next_at = now_ms + BACKOFF_S[i < BACKOFF_LEN ? i : BACKOFF_LEN - 1] * 1000u;
}

bool reconnect_due(reconnect_t *r, uint32_t now_ms)
{
    if (!r->active || r->in_flight || !reached(now_ms, r->next_at)) {
        return false;
    }
    r->attempts++;
    r->in_flight = true;
    return true;
}
