#ifndef VOICECANVAS_BOARD_CONFIG_H
#define VOICECANVAS_BOARD_CONFIG_H

/*
 * VoiceCanvas Rev1.0 Mainboard GPIO Map
 * 100% synchronized with hardware/kicad/voicecanvas_main.kicad_sch & .kicad_pcb
 */

#define VC_FIRMWARE_VERSION "1.0.0"

/* 7.3" Spectra 6 E-Paper 4-Wire SPI Interface (J3 24-pin 0.5mm FPC) */
#define VC_PIN_EPD_CS        10
#define VC_PIN_EPD_MOSI      11
#define VC_PIN_EPD_SCLK      12
#define VC_PIN_EPD_DC        13
#define VC_PIN_EPD_RST       14
#define VC_PIN_EPD_BUSY      21
#define VC_PIN_EPD_PWR_EN    15  /* Active-LOW PMOS Q1 (SI2301) */

/* INMP441 I2S Digital MEMS Microphone (J4 6-pin JST-SH -> Mic Sub-board) */
#define VC_PIN_I2S_SCK        6
#define VC_PIN_I2S_WS         7
#define VC_PIN_I2S_SD        17
#define VC_PIN_MIC_PWR_EN    16  /* Active-LOW PMOS Q2 (SI2301) */

/* PCF8563T Ultra-Low-Power Hardware RTC Wakeup (U4) */
#define VC_PIN_I2C_SDA        8
#define VC_PIN_I2C_SCL        9
#define VC_PIN_RTC_INT        4  /* RTC_GPIO4, Active-LOW EXT1 wakeup */
#define VC_PCF8563_ADDR    0x51

/* User Input, Battery Telemetry & Status LED */
#define VC_PIN_PTT_BTN        5  /* RTC_GPIO5, Active-LOW EXT1 wakeup */
#define VC_PIN_BAT_ADC        1  /* ADC1_CH0 via 1M/1M divider (2x scale) */
#define VC_PIN_LED_STAT       2  /* Warm amber LED via 1k resistor */

/* Audio Recording Parameters (16 kHz, 16-bit signed mono PCM -> WAV) */
#define VC_AUDIO_SAMPLE_RATE 16000
#define VC_AUDIO_BITS           16
#define VC_AUDIO_CHANNELS        1

#endif /* VOICECANVAS_BOARD_CONFIG_H */
