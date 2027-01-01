#ifndef SOLARALERT_GOERTZEL_1050HZ_H
#define SOLARALERT_GOERTZEL_1050HZ_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define SA_ALERT_SAMPLE_RATE_HZ 8000U
#define SA_ALERT_BLOCK_SAMPLES 200U /* 25 ms analysis frame */
#define SA_ALERT_TARGET_HZ 1050.0f
#define SA_ALERT_GUARD_LO_HZ 950.0f
#define SA_ALERT_GUARD_HI_HZ 1150.0f

typedef void (*sa_alert_wake_cb_t)(void *ctx, float purity, float snr_ratio);

typedef struct {
    float coeff_target;
    float coeff_guard_lo;
    float coeff_guard_hi;
    float min_rms;
    float min_purity;
    float min_sideband_ratio;
    uint8_t confirm_frames;
    uint8_t consecutive_hits;
    bool alert_active;
    bool speaker_wake_latched;
    float last_target_power;
    float last_purity;
    float last_sideband_ratio;
    sa_alert_wake_cb_t wake_cb;
    void *wake_ctx;
} sa_goertzel_1050_t;

void sa_goertzel_init(sa_goertzel_1050_t *det, uint8_t confirm_frames, sa_alert_wake_cb_t wake_cb, void *wake_ctx);
bool sa_goertzel_process_block(sa_goertzel_1050_t *det, const int16_t *pcm, size_t count);
void sa_goertzel_acknowledge_alert(sa_goertzel_1050_t *det);

#ifdef __cplusplus
}
#endif

#endif /* SOLARALERT_GOERTZEL_1050HZ_H */
