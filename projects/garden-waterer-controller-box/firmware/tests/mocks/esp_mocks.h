#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

void mock_reset_all(void);

bool mock_nvs_init(void);
bool mock_nvs_set_blob(const char *ns, const char *key, const void *data, size_t len);
bool mock_nvs_get_blob(const char *ns, const char *key, void *out, size_t *inout_len);

void mock_gpio_set_level(int pin, int level);
int  mock_gpio_get_level(int pin);

void     mock_adc_set_mv(int channel, uint16_t mv);
uint16_t mock_adc_read_mv(int channel);

void    mock_set_epoch(int64_t epoch);
int64_t mock_get_epoch(void);

void     mock_record_deep_sleep(uint32_t sleep_sec);
uint32_t mock_get_last_deep_sleep(void);
int      mock_get_deep_sleep_count(void);

#ifdef __cplusplus
}
#endif
