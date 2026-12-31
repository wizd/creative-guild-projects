#include "bme280_math.h"
#include <math.h>

static uint16_t u16(const uint8_t *p) { return (uint16_t)(p[0] | p[1] << 8); }
static int16_t s16(const uint8_t *p) { return (int16_t)u16(p); }

void bme280_parse_cal(bme280_cal_t *c, const uint8_t tp[26], const uint8_t h[7])
{
    c->t1 = u16(tp); c->t2 = s16(tp + 2); c->t3 = s16(tp + 4);
    c->p1 = u16(tp + 6);
    c->p2 = s16(tp + 8); c->p3 = s16(tp + 10); c->p4 = s16(tp + 12); c->p5 = s16(tp + 14);
    c->p6 = s16(tp + 16); c->p7 = s16(tp + 18); c->p8 = s16(tp + 20); c->p9 = s16(tp + 22);
    c->h1 = tp[25];
    c->h2 = s16(h);
    c->h3 = h[2];
    c->h4 = (int16_t)((int8_t)h[3] * 16 | (h[4] & 0x0F));
    c->h5 = (int16_t)((int8_t)h[5] * 16 | h[4] >> 4);
    c->h6 = (int8_t)h[6];
}

/* Floating-point compensation from the Bosch BME280 datasheet, section 8.1. */
void bme280_compensate(const bme280_cal_t *c, const uint8_t d[8], float *t_c, float *rh, float *hpa)
{
    int32_t ap = d[0] << 12 | d[1] << 4 | d[2] >> 4;
    int32_t at = d[3] << 12 | d[4] << 4 | d[5] >> 4;
    int32_t ah = d[6] << 8 | d[7];
    *t_c = *rh = *hpa = NAN;
    if (at == 0x80000) return; /* reset value: no conversion has run, nothing else can be compensated */

    double v1 = (at / 16384.0 - c->t1 / 1024.0) * c->t2;
    double v2 = at / 131072.0 - c->t1 / 8192.0;
    v2 = v2 * v2 * c->t3;
    double t_fine = v1 + v2;
    *t_c = (float)(t_fine / 5120.0);

    if (ap != 0x80000) {
        v1 = t_fine / 2.0 - 64000.0;
        v2 = v1 * v1 * c->p6 / 32768.0;
        v2 = v2 + v1 * c->p5 * 2.0;
        v2 = v2 / 4.0 + c->p4 * 65536.0;
        v1 = (c->p3 * v1 * v1 / 524288.0 + c->p2 * v1) / 524288.0;
        v1 = (1.0 + v1 / 32768.0) * c->p1;
        if (v1 != 0.0) {
            double p = 1048576.0 - ap;
            p = (p - v2 / 4096.0) * 6250.0 / v1;
            v1 = c->p9 * p * p / 2147483648.0;
            v2 = p * c->p8 / 32768.0;
            *hpa = (float)((p + (v1 + v2 + c->p7) / 16.0) / 100.0);
        }
    }
    if (ah != 0x8000) {
        double h = t_fine - 76800.0;
        h = (ah - (c->h4 * 64.0 + c->h5 / 16384.0 * h)) *
            (c->h2 / 65536.0 * (1.0 + c->h6 / 67108864.0 * h * (1.0 + c->h3 / 67108864.0 * h)));
        h = h * (1.0 - c->h1 * h / 524288.0);
        *rh = (float)(h > 100.0 ? 100.0 : h < 0.0 ? 0.0 : h);
    }
}

float rh_rebase(float rh, float t0, float t1)
{
    float r = rh * expf(17.62f * t0 / (243.12f + t0) - 17.62f * t1 / (243.12f + t1));
    return r > 100.0f ? 100.0f : r;
}
