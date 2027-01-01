#ifndef LABELSNP_CONFIG_H
#define LABELSNP_CONFIG_H

#include <stdint.h>
#include <stdbool.h>

#ifdef __cplusplus
extern "C" {
#endif

/* LabelSnap BT Rev A — Hardware & Thermal Geometry Constants
 * Aligned with hardware/kicad/labelsnp_bt.kicad_sch (ESP32-S3-MINI-1-N8)
 */
#define LABELSNP_DPI                203U
#define LABELSNP_MAX_DOTS           384U
#define LABELSNP_LINE_BYTES         (LABELSNP_MAX_DOTS / 8U) /* 48 bytes */
#define LABELSNP_STROBE_GROUPS      6U
#define LABELSNP_DOTS_PER_GROUP     64U
#define LABELSNP_BYTES_PER_GROUP    (LABELSNP_DOTS_PER_GROUP / 8U) /* 8 bytes */

/* Nominal Electrical & Thermal Parameters */
#define LABELSNP_VH_NOMINAL_MV      7400U
#define LABELSNP_VBAT_CUTOFF_MV     3300U
#define LABELSNP_VBAT_DERATE_MV     3650U
#define LABELSNP_TEMP_THROTTLE_CX10 550   /* 55.0 C */
#define LABELSNP_TEMP_SHUTDOWN_CX10 680   /* 68.0 C */
#define LABELSNP_TEMP_RECOVER_CX10  500   /* 50.0 C */
#define LABELSNP_DEFAULT_PULSE_US   900U
#define LABELSNP_DEFAULT_COOL_US    250U

/* ESP32-S3-MINI-1-N8 GPIO Mapping (matches labelsnp_bt.kicad_sch) */
#define PIN_TPH_DI          11
#define PIN_TPH_CLK         12
#define PIN_TPH_LAT         10
#define PIN_TPH_STB1        4
#define PIN_TPH_STB2        5
#define PIN_TPH_STB3        6
#define PIN_TPH_STB4        7
#define PIN_TPH_STB5        8
#define PIN_TPH_STB6        9
#define PIN_TPH_NTC_ADC     1
#define PIN_VBAT_ADC        2
#define PIN_VH_ADC          3
#define PIN_PAPER_OUT       15
#define PIN_LID_SW          16
#define PIN_VH_EN_MCU       17
#define PIN_MOT_AIN1        38
#define PIN_MOT_AIN2        39
#define PIN_MOT_BIN1        40
#define PIN_MOT_BIN2        41
#define PIN_MOT_NSLEEP      42
#define PIN_BTN_FEED_PWR    0
#define PIN_LED_RING_PWM    21

#ifdef __cplusplus
}
#endif

#endif /* LABELSNP_CONFIG_H */
