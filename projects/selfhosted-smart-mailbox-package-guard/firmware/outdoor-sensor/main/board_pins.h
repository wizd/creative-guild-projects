#ifndef MAILGUARD_OUTDOOR_BOARD_PINS_H
#define MAILGUARD_OUTDOOR_BOARD_PINS_H

/* Exact GPIO mapping matching hardware/field-sensor-pcb/mailguard-field.kicad_sch */
#define MG_PIN_BAT_ADC        0  /* ADC1_CH0: 200k/200k switched battery divider */
#define MG_PIN_BAT_MEAS_EN_N  1  /* Active-low P-MOSFET Q2 gate for battery divider */
#define MG_PIN_REED_WAKE      2  /* Deep-sleep GPIO wakeup from magnetic door reed switch */
#define MG_PIN_VL53_GPIO1     3  /* Optional VL53L0X data-ready interrupt */
#define MG_PIN_I2C_SDA        4  /* VL53L0X I2C SDA (4.7k pull-up to 3V3_SENS) */
#define MG_PIN_I2C_SCL        5  /* VL53L0X I2C SCL (4.7k pull-up to 3V3_SENS) */
#define MG_PIN_VL53_XSHUT     6  /* VL53L0X hardware shutdown */
#define MG_PIN_SENS_PWR_EN_N  7  /* Active-low P-MOSFET Q1 gate for 3V3_SENS rail */
#define MG_PIN_STATUS_LED     8  /* Active-low debug LED (disabled in field sleep) */

#define MG_VL53L0X_I2C_ADDR   0x29

#endif /* MAILGUARD_OUTDOOR_BOARD_PINS_H */
