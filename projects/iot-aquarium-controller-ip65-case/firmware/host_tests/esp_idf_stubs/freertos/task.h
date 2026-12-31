#ifndef FREERTOS_TASK_H_STUB
#define FREERTOS_TASK_H_STUB
#include "freertos/FreeRTOS.h"
typedef void (*TaskFunction_t)(void *);
void vTaskDelay(uint32_t ticks);
int xTaskCreate(TaskFunction_t fn, const char *name, uint32_t stack, void *arg, unsigned prio, void *out);
#endif
