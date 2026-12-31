#ifndef GUILD16_DISPLAY_TASK_H
#define GUILD16_DISPLAY_TASK_H

#include "esp_err.h"

#ifdef __cplusplus
extern "C" {
#endif

/** Initialize WS2812B RMT driver, status LED, reset button, and start 30 FPS render task. */
esp_err_t display_task_start(void);

#ifdef __cplusplus
}
#endif

#endif /* GUILD16_DISPLAY_TASK_H */
