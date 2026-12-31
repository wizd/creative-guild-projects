#ifndef BOARD_CONFIG_H
#define BOARD_CONFIG_H

#include "sdkconfig.h"

/*
 * Pin mapping for Maker Guild #27 Smart Doorbell
 * Enclosure baseline: 40.5 x 27 mm ESP32-CAM + 46 x 32 mm R7 Button/Audio Daughterboard
 */

#if defined(CONFIG_DOORBELL_BOARD_ESP32S3_CAM)

/* ---- ESP32-S3-CAM Alternative Profile ---- */
#define CAM_PIN_PWDN    (-1)
#define CAM_PIN_RESET   (-1)
#define CAM_PIN_XCLK    15
#define CAM_PIN_SIOD    4
#define CAM_PIN_SIOC    5
#define CAM_PIN_D7      16
#define CAM_PIN_D6      17
#define CAM_PIN_D5      18
#define CAM_PIN_D4      12
#define CAM_PIN_D3      10
#define CAM_PIN_D2      8
#define CAM_PIN_D1      9
#define CAM_PIN_D0      11
#define CAM_PIN_VSYNC   6
#define CAM_PIN_HREF    7
#define CAM_PIN_PCLK    13

#define SDMMC_PIN_CLK   39
#define SDMMC_PIN_CMD   38
#define SDMMC_PIN_D0    40

#define I2S_PIN_BCLK    41
#define I2S_PIN_WS      42
#define I2S_PIN_DOUT    2
#define I2S_PIN_DIN     1

#define IO_I2C_PORT     0
#define IO_I2C_SDA      4
#define IO_I2C_SCL      5

#define FLASH_LED_GPIO  48
#define STAT_LED_GPIO   21
#define STAT_LED_ACTIVE_LOW 0

#else

/* ---- AI-Thinker ESP32-CAM Default Profile (Zero-Conflict Budget) ----
 * Fixed Camera: GPIO0,5,18,19,21,22,23,25,26,27,32,34,35,36,39
 * Reserved PSRAM: GPIO16 (CS), GPIO17 (CLK) -> NEVER TOUCH
 * 1-bit SDMMC: GPIO14 (CLK), GPIO15 (CMD), GPIO2 (D0) -> frees GPIO4, 12, 13
 * Full-Duplex I2S0: GPIO12 (BCLK, 10k pulldown for MTDI!), GPIO13 (WS),
 *                   GPIO1 (DOUT via 470R), GPIO3 (DIN via 1k)
 * Shared I2C0: GPIO26 (SIOD), GPIO27 (SIOC) -> OV2640 (0x30) + AW9523B (0x58)
 */
#define CAM_PIN_PWDN    32
#define CAM_PIN_RESET   (-1)
#define CAM_PIN_XCLK    0
#define CAM_PIN_SIOD    26
#define CAM_PIN_SIOC    27
#define CAM_PIN_D7      35
#define CAM_PIN_D6      34
#define CAM_PIN_D5      39
#define CAM_PIN_D4      36
#define CAM_PIN_D3      21
#define CAM_PIN_D2      19
#define CAM_PIN_D1      18
#define CAM_PIN_D0      5
#define CAM_PIN_VSYNC   25
#define CAM_PIN_HREF    23
#define CAM_PIN_PCLK    22

#define SDMMC_PIN_CLK   14
#define SDMMC_PIN_CMD   15
#define SDMMC_PIN_D0    2

#define I2S_PIN_BCLK    12
#define I2S_PIN_WS      13
#define I2S_PIN_DOUT    1
#define I2S_PIN_DIN     3

#define IO_I2C_PORT     0
#define IO_I2C_SDA      26
#define IO_I2C_SCL      27

#define FLASH_LED_GPIO  4
#define STAT_LED_GPIO   33
#define STAT_LED_ACTIVE_LOW 1

#endif /* board profile */

/* AW9523B I2C GPIO + 8-ch Constant-Current LED Driver on 46x32mm Button PCB */
#define AW9523_I2C_ADDR         0x58U /* AD0=GND, AD1=GND */
#define AW9523_P1_BIT_BUTTON    0U    /* P1_0: active-LOW doorbell switch */
#define AW9523_P1_BIT_PIR       1U    /* P1_1: active-HIGH AM312 PIR output */
#define AW9523_P1_BIT_AMP_SD    2U    /* P1_2: HIGH enables MAX98357A, LOW shuts down */

/* HTTP server ports */
#define DOORBELL_HTTP_PORT      80
#define DOORBELL_STREAM_PORT    81

/* SD Card mount point */
#define DOORBELL_SD_MOUNT_POINT "/sdcard"
#define DOORBELL_EVENTS_DIR     "/sdcard/events"
#define DOORBELL_INDEX_PATH     "/sdcard/events/index.jsonl"

#endif /* BOARD_CONFIG_H */
