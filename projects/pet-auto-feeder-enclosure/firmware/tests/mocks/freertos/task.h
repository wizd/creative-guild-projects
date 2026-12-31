#ifndef MOCK_FREERTOS_TASK_H
#define MOCK_FREERTOS_TASK_H

#include "freertos/FreeRTOS.h"

typedef void (*TaskFunction_t)(void *);

void vTaskDelay(TickType_t ticks);
void vTaskDelete(TaskHandle_t handle);
BaseType_t xTaskCreate(TaskFunction_t fn, const char *name, uint32_t stack,
                       void *param, uint32_t prio, TaskHandle_t *out);

#endif
