#ifndef ESP_LOG_H_STUB
#define ESP_LOG_H_STUB
#include "esp_err.h"
#include <stdio.h>
#define ESP_LOGI(tag, fmt, ...) ((void)tag, (void)printf(fmt, ##__VA_ARGS__))
#define ESP_LOGW(tag, fmt, ...) ((void)tag, (void)printf(fmt, ##__VA_ARGS__))
#define ESP_LOGE(tag, fmt, ...) ((void)tag, (void)printf(fmt, ##__VA_ARGS__))
#endif
