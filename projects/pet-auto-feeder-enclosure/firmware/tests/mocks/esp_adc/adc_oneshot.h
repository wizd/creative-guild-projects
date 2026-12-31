#ifndef MOCK_ADC_ONESHOT_H
#define MOCK_ADC_ONESHOT_H

#include "esp_err.h"

typedef void *adc_oneshot_unit_handle_t;
typedef enum { ADC_UNIT_1 = 0 } adc_unit_t;
typedef enum { ADC_ULP_MODE_DISABLE = 0 } adc_ulp_mode_t;
typedef enum {
    ADC_CHANNEL_0 = 0, ADC_CHANNEL_1, ADC_CHANNEL_2, ADC_CHANNEL_3,
    ADC_CHANNEL_4, ADC_CHANNEL_5, ADC_CHANNEL_6, ADC_CHANNEL_7
} adc_channel_t;
typedef enum { ADC_BITWIDTH_12 = 12 } adc_bitwidth_t;
typedef enum { ADC_ATTEN_DB_12 = 3 } adc_atten_t;

typedef struct {
    adc_unit_t     unit_id;
    adc_ulp_mode_t ulp_mode;
} adc_oneshot_unit_init_cfg_t;

typedef struct {
    adc_bitwidth_t bitwidth;
    adc_atten_t    atten;
} adc_oneshot_chan_cfg_t;

esp_err_t adc_oneshot_new_unit(const adc_oneshot_unit_init_cfg_t *cfg, adc_oneshot_unit_handle_t *out);
esp_err_t adc_oneshot_config_channel(adc_oneshot_unit_handle_t handle, adc_channel_t ch, const adc_oneshot_chan_cfg_t *cfg);
esp_err_t adc_oneshot_read(adc_oneshot_unit_handle_t handle, adc_channel_t ch, int *out_raw);

void mock_adc_set_raw(int raw);

#endif
