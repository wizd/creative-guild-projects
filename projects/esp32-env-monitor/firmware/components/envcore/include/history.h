#pragma once
#include "sample.h"

#define HIST_STEP_S 120 /* one averaged point every 2 minutes */
#define HIST_POINTS 720 /* = 24 h */

typedef struct {
    float pt[CH_COUNT][HIST_POINTS];
    uint16_t head, count; /* head = next slot to write */
    float sum[CH_COUNT];
    uint16_t n[CH_COUNT];
    uint32_t bucket_start_s, last_close_s, last_add_s;
    bool started;
} history_t;

/* Add a sample at uptime now_s. Closes the current bucket when HIST_STEP_S has passed. */
void history_add(history_t *h, const sample_t *s, uint32_t now_s);
/* i = 0 is the oldest point. */
float history_get(const history_t *h, channel_t ch, int i);
/* Mean of the newest `points` closed buckets plus the open one; NAN if there is no data. */
float history_recent_mean(const history_t *h, channel_t ch, int points);
bool history_range(const history_t *h, channel_t ch, float *lo, float *hi);
