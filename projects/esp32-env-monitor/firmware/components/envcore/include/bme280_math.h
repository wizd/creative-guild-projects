#pragma once
#include <stdint.h>

typedef struct {
    uint16_t t1; int16_t t2, t3;
    uint16_t p1; int16_t p2, p3, p4, p5, p6, p7, p8, p9;
    uint8_t h1; int16_t h2; uint8_t h3; int16_t h4, h5; int8_t h6;
} bme280_cal_t;

/* tp = 26 bytes from register 0x88, h = 7 bytes from register 0xE1 */
void bme280_parse_cal(bme280_cal_t *c, const uint8_t tp[26], const uint8_t h[7]);

/* data = 8 bytes from register 0xF7. Skipped measurements come back as NAN. */
void bme280_compensate(const bme280_cal_t *c, const uint8_t data[8], float *t_c, float *rh, float *hpa);

/* Relative humidity of the same air at another temperature (Magnus formula). Used with the
 * temperature offset: self-heating raises T and lowers RH together. */
float rh_rebase(float rh, float t_from, float t_to);
