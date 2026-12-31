#pragma once

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Fallback defaults when building host-native tests outside ESP-IDF Kconfig */
#ifndef CONFIG_GROW02_VALVE_ACTIVE_HIGH
#define CONFIG_GROW02_VALVE_ACTIVE_HIGH 1
#endif

#ifndef CONFIG_GROW02_DEFAULT_ACTIVE_ZONES
#define CONFIG_GROW02_DEFAULT_ACTIVE_ZONES 2
#endif

#ifndef CONFIG_GROW02_MAX_CONCURRENT_VALVES
#define CONFIG_GROW02_MAX_CONCURRENT_VALVES 1
#endif

#ifndef CONFIG_GROW02_DEFAULT_TZ
#define CONFIG_GROW02_DEFAULT_TZ "CST-8"
#endif

#ifndef CONFIG_GROW02_NTP_SERVER_PRIMARY
#define CONFIG_GROW02_NTP_SERVER_PRIMARY "ntp.aliyun.com"
#endif

#ifndef CONFIG_GROW02_NTP_SERVER_SECONDARY
#define CONFIG_GROW02_NTP_SERVER_SECONDARY "pool.ntp.org"
#endif

#ifndef CONFIG_GROW02_AP_SSID_PREFIX
#define CONFIG_GROW02_AP_SSID_PREFIX "GROW02-Setup"
#endif

#ifndef CONFIG_GROW02_MDNS_HOSTNAME
#define CONFIG_GROW02_MDNS_HOSTNAME "grow02"
#endif

#ifndef CONFIG_GROW02_WAKE_INTERVAL_SEC
#define CONFIG_GROW02_WAKE_INTERVAL_SEC 1800
#endif

#ifndef CONFIG_GROW02_WEB_WINDOW_SEC
#define CONFIG_GROW02_WEB_WINDOW_SEC 600
#endif

#ifndef CONFIG_GROW02_LOW_BAT_CUTOFF_MV
#define CONFIG_GROW02_LOW_BAT_CUTOFF_MV 11200
#endif

/* Hardware GPIO & ADC1 mapping — aligned 1:1 with hardware/kicad/sheet_mcu_power.kicad_sch */
#if defined(CONFIG_IDF_TARGET_ESP32S3)

#define GROW02_PIN_VALVE_1         9
#define GROW02_PIN_VALVE_2         10
#define GROW02_PIN_VALVE_3         11
#define GROW02_PIN_VALVE_4         12

#define GROW02_PIN_SENSOR_PWR_EN   8
#define GROW02_PIN_BTN_WAKE_CFG    7
#define GROW02_PIN_LED_STATUS      13
#define GROW02_PIN_RAIN_SENSE      14
#define GROW02_PIN_I2C_SDA         15
#define GROW02_PIN_I2C_SCL         16

/* ADC1 channels on ESP32-S3 (GPIO1, GPIO2, GPIO4, GPIO5, GPIO6) */
#define GROW02_ADC_CH_SOIL_1       0   /* GPIO1 */
#define GROW02_ADC_CH_SOIL_2       1   /* GPIO2 */
#define GROW02_ADC_CH_SOIL_3       3   /* GPIO4 */
#define GROW02_ADC_CH_SOIL_4       4   /* GPIO5 */
#define GROW02_ADC_CH_VBAT         5   /* GPIO6 */

#else /* Default: ESP32-WROOM-32E (GROW-02 R1 28x51mm carrier board) */

#define GROW02_PIN_VALVE_1         26  /* RTC_GPIO7, clean boot, 100k external pulldown */
#define GROW02_PIN_VALVE_2         27  /* RTC_GPIO17, clean boot, 100k external pulldown */
#define GROW02_PIN_VALVE_3         18  /* Clean boot, 100k external pulldown */
#define GROW02_PIN_VALVE_4         19  /* Clean boot, 100k external pulldown */

#define GROW02_PIN_SENSOR_PWR_EN   25  /* RTC_GPIO6, drives Q5/Q6 3.3V sensor load switch */
#define GROW02_PIN_BTN_WAKE_CFG    33  /* RTC_GPIO8, EXT0 deep-sleep wake, active-LOW */
#define GROW02_PIN_LED_STATUS      23  /* Visible through GROW-02 R1 clear PC lid */
#define GROW02_PIN_RAIN_SENSE      13  /* Optional dry-contact rain/float switch, active-LOW */
#define GROW02_PIN_I2C_SDA         21  /* Expansion header (DS3231 / BME280 / INA219) */
#define GROW02_PIN_I2C_SCL         22

/* ADC1 channels on ESP32 (WiFi-safe, input-only GPIOs for soil sensors) */
#define GROW02_ADC_CH_SOIL_1       0   /* GPIO36 / SENSOR_VP */
#define GROW02_ADC_CH_SOIL_2       3   /* GPIO39 / SENSOR_VN */
#define GROW02_ADC_CH_SOIL_3       6   /* GPIO34 */
#define GROW02_ADC_CH_SOIL_4       7   /* GPIO35 */
#define GROW02_ADC_CH_VBAT         4   /* GPIO32 (100k / 22k voltage divider) */

#endif

/* Electrical constants matching sheet_mcu_power.kicad_sch */
#define GROW02_VBAT_R_TOP_KOHM     100.0f
#define GROW02_VBAT_R_BOT_KOHM     22.0f
#define GROW02_VBAT_DIVIDER_RATIO  ((GROW02_VBAT_R_TOP_KOHM + GROW02_VBAT_R_BOT_KOHM) / GROW02_VBAT_R_BOT_KOHM)
#define GROW02_SENSOR_SETTLE_MS    150
#define GROW02_ADC_SAMPLES_PER_CH  16

#ifdef __cplusplus
}
#endif
