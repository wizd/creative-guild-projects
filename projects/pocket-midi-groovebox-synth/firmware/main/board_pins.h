#ifndef POCKETSYNTH_BOARD_PINS_H
#define POCKETSYNTH_BOARD_PINS_H

/*
 * PocketSynth Rev1.0 GPIO Pinout Contract
 * Must remain 1:1 synchronized with hardware/kicad/pocketsynth.kicad_sch and SPEC.md.
 * Target MCU: ESP32-S3-WROOM-1-N16R8
 */

/* I2S Stereo DAC (U2: PCM5102APWR) */
#define PS_PIN_I2S_BCK      4
#define PS_PIN_I2S_WS       5
#define PS_PIN_I2S_DIN      6

/* Headphone Amp Shutdown (U3: MAX97220AETE+, Active-High Enable) */
#define PS_PIN_AMP_SHDN_N   7

/* 1.3" SH1106/SSD1306 OLED (J3, I2C 400kHz, addr 0x3C) */
#define PS_PIN_I2C_SDA      8
#define PS_PIN_I2C_SCL      9
#define PS_OLED_I2C_ADDR    0x3C

/* 5x4 Diode-Isolated Tactile Key Matrix (SW1..SW20) */
#define PS_KEY_ROWS         4
#define PS_KEY_COLS         5
#define PS_PIN_KEY_R0       10
#define PS_PIN_KEY_R1       11
#define PS_PIN_KEY_R2       12
#define PS_PIN_KEY_R3       13
#define PS_PIN_KEY_C0       14
#define PS_PIN_KEY_C1       15
#define PS_PIN_KEY_C2       16
#define PS_PIN_KEY_C3       17
#define PS_PIN_KEY_C4       18

/* Native USB-FS (J1 USB-C + U8 USBLC6-2SC6, TinyUSB MIDI) */
#define PS_PIN_USB_DN       19
#define PS_PIN_USB_DP       20

/* 16x Step Status LEDs via 2x 74HC595D Shift Registers (U6, U7) */
#define PS_PIN_LED_SER      38
#define PS_PIN_LED_SRCLK    39
#define PS_PIN_LED_RCLK     40
#define PS_PIN_LED_OE_N     41

/* Real-Time Filter Knobs & Battery Monitor (ADC1) */
#define PS_PIN_POT_CUTOFF   1   /* ADC1_CH0 (RV1) */
#define PS_PIN_POT_RESO     2   /* ADC1_CH1 (RV2) */
#define PS_PIN_BAT_ADC      3   /* ADC1_CH2 (R27/R28 divider) */

#endif /* POCKETSYNTH_BOARD_PINS_H */
