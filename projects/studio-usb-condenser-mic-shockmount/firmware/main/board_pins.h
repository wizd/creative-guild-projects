/*
 * QuadMic USB R2.0 — ESP32-S3-WROOM-1 Pin Assignment
 * Matches hardware/pcb/quadmic-usb.kicad_sch & quadmic-usb.kicad_pcb 1:1
 * MIT License — Copyright (c) 2026 Creative Guild Contributors
 */

#ifndef QUADMIC_BOARD_PINS_H
#define QUADMIC_BOARD_PINS_H

/* I2S0: Dual ICS-43434 / INMP441 MEMS Array (J2 V02 Daughterboard) */
#define PIN_I2S_MIC_SCK      4
#define PIN_I2S_MIC_WS       5
#define PIN_I2S_MIC_SD       6

/* I2S0/ADC: PCM1808PW 24-bit 48kHz ADC (OPA1656 Analog Electret Path A) */
#define PIN_I2S_ADC_MCK      7
#define PIN_I2S_ADC_BCK      15
#define PIN_I2S_ADC_WS       16
#define PIN_I2S_ADC_DOUT     17

/* I2S1: PCM5102APWR Stereo DAC -> MAX97220 Direct Headphone Monitor */
#define PIN_I2S_DAC_BCK      18
#define PIN_I2S_DAC_WS       8
#define PIN_I2S_DAC_DIN      9

/* Headphone amp & LED Power Gate (pre-enumeration < 100 mA safety) */
#define PIN_HP_SHDN          10  /* High = MAX97220 active, Low = clickless shutdown */
#define PIN_LED_PWR_EN       11  /* Active-LOW P-MOSFET Q1 gate: drive LOW after USB enum */

/* M06 Bottom Rotary Gain Encoder (EC11 + push switch) */
#define PIN_ENC_A            12
#define PIN_ENC_B            13
#define PIN_ENC_SW           14

/* M16 Top Tap-to-Mute (TTP223-BA6) & M15 12x WS2812B-2020 RGB Ring */
#define PIN_TTP_MUTE_INT     21
#define PIN_RGB_DIN          47
#define PIN_MIC_MODE_SEL     48  /* LOW = Dual MEMS V02, HIGH = OPA1656+PCM1808 Analog */

/* Native USB-OTG FS (ESP32-S3 fixed pins) */
#define PIN_USB_DN           19
#define PIN_USB_DP           20

#define QUADMIC_RGB_LED_COUNT 12U

#endif /* QUADMIC_BOARD_PINS_H */
