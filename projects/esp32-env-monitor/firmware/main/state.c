#include "state.h"
#include <math.h>
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"

static SemaphoreHandle_t mtx;
static state_t cur;
static history_t hist;

void state_init(void)
{
    mtx = xSemaphoreCreateMutex();
    configASSERT(mtx);
    for (int c = 0; c < CH_COUNT; c++) cur.sample.v[c] = NAN;
    cur.sample.pm1 = cur.sample.pm10 = NAN;
}

void state_set(const state_t *s, uint32_t now_s)
{
    xSemaphoreTake(mtx, portMAX_DELAY);
    cur = *s;
    history_add(&hist, &s->sample, now_s);
    xSemaphoreGive(mtx);
}

state_t state_get(void)
{
    xSemaphoreTake(mtx, portMAX_DELAY);
    state_t s = cur;
    xSemaphoreGive(mtx);
    return s;
}

const history_t *history_lock(void)
{
    xSemaphoreTake(mtx, portMAX_DELAY);
    return &hist;
}

void history_unlock(void) { xSemaphoreGive(mtx); }

uint32_t uptime_s(void) { return (uint32_t)(esp_timer_get_time() / 1000000); }
