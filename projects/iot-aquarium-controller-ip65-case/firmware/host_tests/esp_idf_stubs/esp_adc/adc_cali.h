#ifndef ADC_CALI_H_STUB
#define ADC_CALI_H_STUB
#include "esp_adc/adc_oneshot.h"
#define ADC_CALI_SCHEME_LINE_FITTING_SUPPORTED 1
typedef struct adc_cali_scheme_t *adc_cali_handle_t;
typedef struct { adc_unit_t unit_id; adc_atten_t atten; adc_bitwidth_t bitwidth; } adc_cali_line_fitting_config_t;
esp_err_t adc_cali_create_scheme_line_fitting(const adc_cali_line_fitting_config_t *cfg, adc_cali_handle_t *out);
esp_err_t adc_cali_raw_to_voltage(adc_cali_handle_t h, int raw, int *voltage);
#endif
