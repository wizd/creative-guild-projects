/**
 * @file encoder.h
 * @brief Dual hardware PCNT quadrature encoder interface (ESP-IDF 5.x pulse_cnt API).
 */
#ifndef R150_ENCODER_H
#define R150_ENCODER_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    int pin_l_a;
    int pin_l_b;
    int pin_r_a;
    int pin_r_b;
    bool invert_left;
    bool invert_right;
    uint32_t glitch_filter_ns;  /* Default 1000 ns hardware glitch filter */
} encoder_cfg_t;

int encoder_init(const encoder_cfg_t *cfg);
void encoder_read_deltas(int32_t *out_delta_left, int32_t *out_delta_right);
void encoder_get_totals(int64_t *out_total_left, int64_t *out_total_right);
void encoder_reset(void);

#ifdef __cplusplus
}
#endif

#endif /* R150_ENCODER_H */
