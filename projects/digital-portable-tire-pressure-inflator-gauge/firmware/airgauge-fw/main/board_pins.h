#ifndef AIRGAUGE_BOARD_PINS_H
#define AIRGAUGE_BOARD_PINS_H

/*
 * AirGauge Tire Rev 2.0 Pinout — 1:1 Verified Against hardware/airgauge_pcb/airgauge_tire.kicad_sch
 * MCU: ESP32-C3-MINI-1-N4
 */

/* ST7789 1.54" 240x240 SPI TFT Display (J4 FPC12) */
#define PIN_LCD_RST          0
#define PIN_LCD_DC           3
#define PIN_SPI_SCK          4
#define PIN_SPI_MOSI         7
#define PIN_LCD_CS          10

/* Analog Sensing (Redundant ADC1 channels alongside ADS1115 16-bit I2C ADC) */
#define PIN_PRESS_ADC        1   /* ADC1_CH1: XGZP6847A 0.5-4.5V scaled 10k/15k -> 0.3-2.7V */
#define PIN_VBAT_ADC         2   /* ADC1_CH2: 3S 0-12.6V scaled 100k/27k -> 0-2.68V */

/* I2C0 Bus: U5 ADS1115 (0x48), Optional XGZP6847D (0x6D), U10 PCF8574T (0x20) */
#define PIN_I2C_SDA          5
#define PIN_I2C_SCL          6
#define I2C_ADDR_ADS1115  0x48
#define I2C_ADDR_XGZP_I2C 0x6D
#define I2C_ADDR_PCF8574  0x20

/* Actuators & Direct Keys */
#define PIN_LED_PWM          8   /* Q3 AO3400A Emergency White LED (LEDC PWM) */
#define PIN_KEY_MODE         9   /* SW3 'M' Mode/Unit tactile switch (active-low) */
#define PIN_PUMP_CTRL       20   /* U4 EL817S -> U6 TC4427A -> Q1 IRL3803S 30A Pump */
#define PIN_KEY_POWER       21   /* SW4 'Power' Start/Stop tactile switch (active-low) */

/* Native USB-C Serial/JTAG (Web Serial Calibration & Telemetry) */
#define PIN_USB_DN          18
#define PIN_USB_DP          19

/* PCF8574T I2C Expander (U10 @ 0x20) Bit Assignments */
#define EXP_BIT_KEY_MINUS    0   /* SW1 '-' Decrease target (active-low) */
#define EXP_BIT_KEY_PLUS     1   /* SW2 '+' Increase target (active-low) */
#define EXP_BIT_BLEED_CTRL   2   /* Q2 AO3400A Relief/Calibration Bleed Valve */
#define EXP_BIT_LCD_BL       3   /* Display backlight enable */
#define EXP_BIT_UVLO_OK      4   /* U7 LM393 3S 9.3V HW UVLO comparator status */
#define EXP_BIT_BUZZER       5   /* Optional completion chime */

/* Hardware Divider Ratios Matching Schematic */
#define PRESS_DIVIDER_RATIO  ((10.0 + 15.0) / 15.0)   /* R5=10k, R6=15k -> Vsens = Vadc * 1.6667 */
#define VBAT_DIVIDER_RATIO   ((100.0 + 27.0) / 27.0)  /* R7=100k, R8=27k -> Vbat = Vadc * 4.7037 */

#endif /* AIRGAUGE_BOARD_PINS_H */
