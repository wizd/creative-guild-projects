#pragma once

// BiasSync TV v1.0.0 — Hardware Pin Map (Matches hardware/kicad/biassync_tv.kicad_sch)
// MCU: ESP32-S3-MINI-1-N8

#define BIASSYNC_PIN_LED_CH_A      10   // RMT TX Ch0 -> SN74AHCT125 1A -> 330R -> J3.DATA
#define BIASSYNC_PIN_LED_CH_B      11   // RMT TX Ch1 -> SN74AHCT125 2A -> 330R -> J4.DATA
#define BIASSYNC_PIN_LED_OE_N      12   // Active-LOW Output Enable for SN74AHCT125 (10k pull-up)

#define BIASSYNC_PIN_I2S_SCK       4    // INMP441 SCK
#define BIASSYNC_PIN_I2S_WS        5    // INMP441 WS
#define BIASSYNC_PIN_I2S_SD        6    // INMP441 SD (L/R strapped to GND -> Left slot)

#define BIASSYNC_PIN_IR_RX         7    // IRM-H638T 38kHz IR receiver under +Z optical window
#define BIASSYNC_PIN_I2C_SDA       8    // VEML7700 ambient light sensor SDA
#define BIASSYNC_PIN_I2C_SCL       9    // VEML7700 ambient light sensor SCL

#define BIASSYNC_PIN_STATUS_LED    2    // Onboard green status LED
#define BIASSYNC_PIN_BTN_BOOT      0    // BOOT / standalone mode cycle tactile button
