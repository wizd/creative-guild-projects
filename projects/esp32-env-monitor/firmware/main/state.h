#pragma once
#include "history.h"

typedef struct {
    sample_t sample;
    bool bme_ok, lux_ok, pm_ok;
    uint32_t cycles; /* completed acquisition loops */
} state_t;

void state_init(void);
void state_set(const state_t *s, uint32_t now_s); /* also feeds the history */
state_t state_get(void);
/* Access to the history under the state lock. */
const history_t *history_lock(void);
void history_unlock(void);
uint32_t uptime_s(void);
