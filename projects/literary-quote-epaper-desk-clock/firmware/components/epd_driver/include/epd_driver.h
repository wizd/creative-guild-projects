#ifndef QUOTECLOCK_EPD_DRIVER_H
#define QUOTECLOCK_EPD_DRIVER_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Exact GPIO mapping matching hardware/kicad/quoteclock.kicad_sch (ESP32-C3-MINI-1-N4) */
#define QC_PIN_BAT_ADC    0
#define QC_PIN_EPD_PWR_EN 1   /* Active-LOW P-MOSFET Q2 gate */
#define QC_PIN_ENC_SW     2   /* RTC deep-sleep wake capable */
#define QC_PIN_RTC_INT    3   /* DS3231 INT#/SQW deep-sleep wake capable */
#define QC_PIN_EPD_SCK    4
#define QC_PIN_EPD_MOSI   5
#define QC_PIN_EPD_CS     6
#define QC_PIN_EPD_DC     7
#define QC_PIN_I2C_SDA    8
#define QC_PIN_EPD_BUSY   9   /* Isolated via 2.2k R10 from BOOT SW1 */
#define QC_PIN_I2C_SCL    10
#define QC_PIN_ENC_A      20
#define QC_PIN_ENC_B      21

int qc_epd_power_on(void);
void qc_epd_power_off(void);
int qc_epd_init_panel(bool partial_mode);
int qc_epd_push_frame(const uint8_t *fb_1bit, size_t len, bool full_refresh);
void qc_epd_deep_sleep(void);

#endif
