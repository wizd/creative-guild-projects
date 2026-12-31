// SPDX-License-Identifier: MIT
// GPIO map of the 80x50 mm board. hardware/scripts/check_pins.py compares this
// file with the schematic, so change both together.
#pragma once
#include "driver/gpio.h"

#define PIN_BTN_VOLDN GPIO_NUM_32
#define PIN_BTN_PREV GPIO_NUM_33
#define PIN_BTN_PLAY GPIO_NUM_25 // RTC capable, wakes the chip from deep sleep
#define PIN_BTN_NEXT GPIO_NUM_26
#define PIN_BTN_VOLUP GPIO_NUM_27

#define PIN_I2S_BCLK GPIO_NUM_18
#define PIN_I2S_LRCK GPIO_NUM_19
#define PIN_I2S_DIN GPIO_NUM_17   // data into the DAC and amplifiers
#define PIN_DAC_XSMT GPIO_NUM_16  // high = PCM5102A unmuted
#define PIN_AMP_SD GPIO_NUM_4     // high = MAX98357A pair enabled

#define PIN_I2C_SDA GPIO_NUM_21
#define PIN_I2C_SCL GPIO_NUM_22

#define PIN_LED_BLUE GPIO_NUM_14 // high = on
#define PIN_LED_RED GPIO_NUM_2   // high = on, shared with the charger output
#define PIN_BUZZER GPIO_NUM_13   // high = on

#define PIN_VBAT_SENSE GPIO_NUM_34 // half of the cell voltage
#define PIN_VBUS_SENSE GPIO_NUM_35 // 0.6 x USB voltage
#define PIN_CHRG_SENSE GPIO_NUM_39 // low while charging
