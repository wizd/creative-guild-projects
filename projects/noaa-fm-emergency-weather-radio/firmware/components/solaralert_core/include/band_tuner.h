#ifndef SOLARALERT_BAND_TUNER_H
#define SOLARALERT_BAND_TUNER_H

#include "solaralert_types.h"

#ifdef __cplusplus
extern "C" {
#endif

#define SA_FM_MIN_KHZ 64000U
#define SA_FM_MAX_KHZ 108000U
#define SA_AM_MIN_KHZ 520U
#define SA_AM_MAX_KHZ 1710U
#define SA_NOAA_CHANNEL_COUNT 7U

extern const uint32_t SA_NOAA_FREQS_KHZ[SA_NOAA_CHANNEL_COUNT];

typedef struct {
    sa_band_t band;
    uint32_t freq_khz;
    uint16_t fm_step_khz; /* 50, 100, or 200 */
    uint16_t am_step_khz; /* 9 or 10 */
    uint8_t noaa_ch_idx;  /* 0..6 for WX1..WX7 */
} sa_tuner_state_t;

void sa_tuner_init(sa_tuner_state_t *st, uint16_t fm_step_khz, uint16_t am_step_khz);
bool sa_tuner_is_valid_freq(sa_band_t band, uint32_t freq_khz);
bool sa_tuner_set_band(sa_tuner_state_t *st, sa_band_t band);
bool sa_tuner_tune(sa_tuner_state_t *st, sa_band_t band, uint32_t freq_khz);
bool sa_tuner_tune_noaa_channel(sa_tuner_state_t *st, uint8_t ch_idx);
uint32_t sa_tuner_step(sa_tuner_state_t *st, int32_t steps);
int sa_tuner_noaa_freq_to_index(uint32_t freq_khz);

#ifdef __cplusplus
}
#endif

#endif /* SOLARALERT_BAND_TUNER_H */
