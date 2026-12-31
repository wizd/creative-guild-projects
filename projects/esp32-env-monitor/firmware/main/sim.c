#include "sim.h"
#include <math.h>
#include "esp_random.h"

static float noise(float amp) { return amp * ((float)(esp_random() % 2001) / 1000.0f - 1.0f); }

void sim_sample(state_t *s, uint32_t t)
{
    float day = (float)(t % 86400) / 86400.0f * 6.28318f;
    float sun = fmaxf(0, sinf(day));
    float cook = expf(-powf(((float)(t % 86400) - 45000.0f) / 2400.0f, 2)); /* one PM2.5 event per day */
    s->sample.v[CH_TEMP] = 23.0f + 2.8f * sinf(day - 0.8f) + noise(0.05f);
    s->sample.v[CH_HUM] = 52.0f - 9.0f * sinf(day - 0.8f) + noise(0.3f);
    s->sample.v[CH_PRES] = 1013.0f + 2.5f * sinf(day * 2.0f) + noise(0.1f);
    s->sample.v[CH_LUX] = 5.0f + 620.0f * sun + noise(2.0f);
    s->sample.v[CH_PM25] = roundf(18.0f + 6.0f * sinf(day + 1.0f) + 70.0f * cook + noise(1.5f));
    s->sample.pm1 = roundf(s->sample.v[CH_PM25] * 0.7f);
    s->sample.pm10 = roundf(s->sample.v[CH_PM25] * 1.25f);
    s->bme_ok = s->lux_ok = s->pm_ok = true;
}
