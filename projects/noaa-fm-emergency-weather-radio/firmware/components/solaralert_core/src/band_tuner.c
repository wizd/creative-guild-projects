#include "band_tuner.h"

const uint32_t SA_NOAA_FREQS_KHZ[SA_NOAA_CHANNEL_COUNT] = {
    162400U, /* WX1 - 162.400 MHz */
    162425U, /* WX2 - 162.425 MHz */
    162450U, /* WX3 - 162.450 MHz */
    162475U, /* WX4 - 162.475 MHz */
    162500U, /* WX5 - 162.500 MHz */
    162525U, /* WX6 - 162.525 MHz */
    162550U, /* WX7 - 162.550 MHz */
};

void sa_tuner_init(sa_tuner_state_t *st, uint16_t fm_step_khz, uint16_t am_step_khz) {
    if (!st) return;
    st->fm_step_khz = (fm_step_khz == 50U || fm_step_khz == 100U || fm_step_khz == 200U) ? fm_step_khz : 100U;
    st->am_step_khz = (am_step_khz == 9U || am_step_khz == 10U) ? am_step_khz : 10U;
    st->band = SA_BAND_FM;
    st->freq_khz = 98500U;
    st->noaa_ch_idx = 0U;
}

int sa_tuner_noaa_freq_to_index(uint32_t freq_khz) {
    for (uint8_t i = 0; i < SA_NOAA_CHANNEL_COUNT; ++i) {
        if (SA_NOAA_FREQS_KHZ[i] == freq_khz) {
            return (int)i;
        }
    }
    return -1;
}

bool sa_tuner_is_valid_freq(sa_band_t band, uint32_t freq_khz) {
    switch (band) {
        case SA_BAND_FM:
            return (freq_khz >= SA_FM_MIN_KHZ) && (freq_khz <= SA_FM_MAX_KHZ);
        case SA_BAND_AM:
            return (freq_khz >= SA_AM_MIN_KHZ) && (freq_khz <= SA_AM_MAX_KHZ);
        case SA_BAND_NOAA_WB:
            return sa_tuner_noaa_freq_to_index(freq_khz) >= 0;
        default:
            return false;
    }
}

bool sa_tuner_set_band(sa_tuner_state_t *st, sa_band_t band) {
    if (!st) return false;
    switch (band) {
        case SA_BAND_FM:
            st->band = SA_BAND_FM;
            if (!sa_tuner_is_valid_freq(SA_BAND_FM, st->freq_khz)) {
                st->freq_khz = 98500U;
            }
            return true;
        case SA_BAND_AM:
            st->band = SA_BAND_AM;
            if (!sa_tuner_is_valid_freq(SA_BAND_AM, st->freq_khz)) {
                st->freq_khz = 1000U;
            }
            return true;
        case SA_BAND_NOAA_WB:
            st->band = SA_BAND_NOAA_WB;
            if (st->noaa_ch_idx >= SA_NOAA_CHANNEL_COUNT) {
                st->noaa_ch_idx = 0U;
            }
            st->freq_khz = SA_NOAA_FREQS_KHZ[st->noaa_ch_idx];
            return true;
        default:
            return false;
    }
}

bool sa_tuner_tune(sa_tuner_state_t *st, sa_band_t band, uint32_t freq_khz) {
    if (!st || !sa_tuner_is_valid_freq(band, freq_khz)) {
        return false;
    }
    st->band = band;
    st->freq_khz = freq_khz;
    if (band == SA_BAND_NOAA_WB) {
        int idx = sa_tuner_noaa_freq_to_index(freq_khz);
        if (idx >= 0) {
            st->noaa_ch_idx = (uint8_t)idx;
        }
    }
    return true;
}

bool sa_tuner_tune_noaa_channel(sa_tuner_state_t *st, uint8_t ch_idx) {
    if (!st || ch_idx >= SA_NOAA_CHANNEL_COUNT) {
        return false;
    }
    st->band = SA_BAND_NOAA_WB;
    st->noaa_ch_idx = ch_idx;
    st->freq_khz = SA_NOAA_FREQS_KHZ[ch_idx];
    return true;
}

uint32_t sa_tuner_step(sa_tuner_state_t *st, int32_t steps) {
    if (!st) return 0U;
    if (st->band == SA_BAND_NOAA_WB) {
        int32_t idx = ((int32_t)st->noaa_ch_idx + steps) % (int32_t)SA_NOAA_CHANNEL_COUNT;
        if (idx < 0) idx += (int32_t)SA_NOAA_CHANNEL_COUNT;
        st->noaa_ch_idx = (uint8_t)idx;
        st->freq_khz = SA_NOAA_FREQS_KHZ[st->noaa_ch_idx];
        return st->freq_khz;
    }

    uint32_t min_f = (st->band == SA_BAND_FM) ? SA_FM_MIN_KHZ : SA_AM_MIN_KHZ;
    uint32_t max_f = (st->band == SA_BAND_FM) ? SA_FM_MAX_KHZ : SA_AM_MAX_KHZ;
    uint32_t step = (st->band == SA_BAND_FM) ? st->fm_step_khz : st->am_step_khz;
    uint32_t span_slots = ((max_f - min_f) / step) + 1U;
    int64_t cur_slot = (int64_t)((st->freq_khz - min_f) / step);
    int64_t next_slot = (cur_slot + steps) % (int64_t)span_slots;
    if (next_slot < 0) next_slot += (int64_t)span_slots;
    st->freq_khz = min_f + (uint32_t)next_slot * step;
    return st->freq_khz;
}
