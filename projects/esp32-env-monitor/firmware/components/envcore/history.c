#include "history.h"
#include <math.h>
#include <string.h>

const char *const channel_key[CH_COUNT] = {"temperature", "humidity", "pressure", "pm25", "illuminance", "aqi"};

static void close_bucket(history_t *h)
{
    for (int c = 0; c < CH_COUNT; c++) {
        h->pt[c][h->head] = h->n[c] ? h->sum[c] / h->n[c] : NAN;
        h->sum[c] = 0;
        h->n[c] = 0;
    }
    h->head = (h->head + 1) % HIST_POINTS;
    if (h->count < HIST_POINTS) h->count++;
}

void history_add(history_t *h, const sample_t *s, uint32_t now_s)
{
    if (!h->started) {
        h->started = true;
        h->bucket_start_s = h->last_close_s = now_s;
    }
    /* A stalled caller produces empty (NAN) points, so the time axis stays correct. */
    if (now_s - h->bucket_start_s > (uint32_t)HIST_STEP_S * HIST_POINTS) {
        h->bucket_start_s = now_s - (uint32_t)HIST_STEP_S * HIST_POINTS;
    }
    while (now_s - h->bucket_start_s >= HIST_STEP_S) {
        close_bucket(h);
        h->bucket_start_s += HIST_STEP_S;
        h->last_close_s = h->bucket_start_s;
    }
    h->last_add_s = now_s;
    for (int c = 0; c < CH_COUNT; c++) {
        if (!isnan(s->v[c])) {
            h->sum[c] += s->v[c];
            h->n[c]++;
        }
    }
}

float history_get(const history_t *h, channel_t ch, int i)
{
    if (i < 0 || i >= h->count) return NAN;
    return h->pt[ch][(h->head + HIST_POINTS - h->count + i) % HIST_POINTS];
}

float history_recent_mean(const history_t *h, channel_t ch, int points)
{
    float sum = 0;
    int n = 0;
    for (int i = h->count - points; i < h->count; i++) {
        float v = history_get(h, ch, i);
        if (!isnan(v)) { sum += v; n++; }
    }
    if (h->n[ch]) { sum += h->sum[ch] / h->n[ch]; n++; }
    return n ? sum / n : NAN;
}

bool history_range(const history_t *h, channel_t ch, float *lo, float *hi)
{
    bool any = false;
    for (int i = 0; i < h->count; i++) {
        float v = history_get(h, ch, i);
        if (isnan(v)) continue;
        if (!any || v < *lo) *lo = v;
        if (!any || v > *hi) *hi = v;
        any = true;
    }
    return any;
}
