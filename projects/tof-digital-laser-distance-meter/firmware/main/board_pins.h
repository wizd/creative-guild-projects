#ifndef LASERTAPE_BOARD_PINS_H
#define LASERTAPE_BOARD_PINS_H

/* Exact 1:1 pin mapping with hardware/kicad/lasertape-mini.kicad_sch */
#define PIN_VBAT_ADC       0   /* ADC1_CH0: 100k/100k battery divider */
#define PIN_BTN_MEAS       1   /* SW1 Measure (short=single, long=continuous) */
#define PIN_BTN_MODE       2   /* SW2 Mode cycle (strapping pin, external 10k pull-up) */
#define PIN_BTN_DATUM      3   /* SW3 Datum toggle (Front / Rear 88mm / Tripod 44mm) */

#define PIN_LCD_SCK        4   /* ST7789V 1.14" 135x240 IPS SPI2 Clock */
#define PIN_LCD_MOSI       5   /* ST7789V SPI2 MOSI */
#define PIN_LCD_DC         6   /* ST7789V Data/Command */
#define PIN_LCD_CS         7   /* ST7789V Chip Select */
#define PIN_LCD_BL         21  /* Backlight PWM via Q2 AO3400A */

#define PIN_I2C_SDA        8   /* I2C0 SDA: VL53L4CX (0x29) + ICM-42688-P (0x68) */
#define PIN_I2C_SCL        9   /* I2C0 SCL: 400 kHz Fast Mode */
#define PIN_TOF_XSHUT      20  /* VL53L4CX Hardware Shutdown */

#define PIN_LASER_AIM_EN   10  /* Q1 AO3400A gate (100k pull-down, <1mW 650nm aiming diode) */

#define I2C_ADDR_VL53L4CX  0x29
#define I2C_ADDR_ICM42688  0x68
#define I2C_ADDR_MPU6050   0x68

#define LASER_AUTO_OFF_MS  30000U /* Hardware/firmware safety watchdog: turn off aiming beam after 30s idle */

#endif /* LASERTAPE_BOARD_PINS_H */
