#ifndef VOICECANVAS_PCF8563_RTC_H
#define VOICECANVAS_PCF8563_RTC_H

#include <stdint.h>
#include "esp_err.h"

/** Initialize I2C bus and clear any pending PCF8563 timer/alarm interrupt flags. */
esp_err_t pcf8563_init(void);

/**
 * Arm the PCF8563 hardware countdown timer to pull /INT (GPIO4) LOW after `seconds`.
 * Allows ESP32-S3 deep sleep with ~0.25 uA RTC standby current.
 */
esp_err_t pcf8563_schedule_wakeup(uint32_t seconds);

#endif /* VOICECANVAS_PCF8563_RTC_H */
