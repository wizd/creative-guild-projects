#ifndef NG_BOARD_PINS_H
#define NG_BOARD_PINS_H

/* Exact GPIO mapping aligned to hardware/kicad/nurseryguard-main.kicad_sch v2.0.0
 * Target: ESP32-S3-WROOM-1-N16R8 (Octal PSRAM occupies GPIO33..GPIO37 — never used here) */

/* OV2640 / OV5640 24-pin DVP Camera Interface (J_CAM) */
#define NG_PIN_CAM_SIOD    4
#define NG_PIN_CAM_SIOC    5
#define NG_PIN_CAM_VSYNC   6
#define NG_PIN_CAM_HREF    7
#define NG_PIN_CAM_XCLK    10
#define NG_PIN_CAM_PCLK    13
#define NG_PIN_CAM_D0      11
#define NG_PIN_CAM_D1      9
#define NG_PIN_CAM_D2      8
#define NG_PIN_CAM_D3      12
#define NG_PIN_CAM_D4      14
#define NG_PIN_CAM_D5      16
#define NG_PIN_CAM_D6      17
#define NG_PIN_CAM_D7      18
#define NG_PIN_CAM_PWDN    21
#define NG_PIN_CAM_RST     47

/* INMP441 I2S Digital MEMS Microphone (I2S0 RX, J_MIC) */
#define NG_PIN_MIC_SCK     40
#define NG_PIN_MIC_WS      41
#define NG_PIN_MIC_SD      42

/* MAX98357A I2S Class-D Audio Amplifier (I2S1 TX, U5 -> J_SPK) */
#define NG_PIN_AMP_BCLK    38
#define NG_PIN_AMP_LRCLK   39
#define NG_PIN_AMP_DIN     48

/* SHT40 Isolated Vented Bay Temp/Humidity Sensor (I2C1, J_SHT40, addr 0x44) */
#define NG_PIN_SHT_SDA     2
#define NG_PIN_SHT_SCL     3
#define NG_SHT40_I2C_ADDR  0x44

/* 940 nm IR LEDs PWM MOSFET (Q1) + Ambient Light Sensor LDR (J_ALS) */
#define NG_PIN_IR_PWM      15
#define NG_PIN_ALS_ADC     1

/* Physical Privacy Shutter Micro-Switch (J_PRIVACY, Active-LOW when shutter closed) */
#define NG_PIN_PRIVACY_SW  45

/* 2700K Warm-White Diffuser Ring PWM MOSFET (Q2 -> J_LIGHT) */
#define NG_PIN_LIGHT_PWM   46

#endif /* NG_BOARD_PINS_H */
