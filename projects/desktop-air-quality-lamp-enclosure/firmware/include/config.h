#pragma once

#include <stdint.h>

// Firmware Identity
#define AIRLIGHT_VERSION          "1.0.0"
#define AIRLIGHT_MODEL            "Myco-AirLight-C3"
#define AIRLIGHT_DEFAULT_HOSTNAME "airlight"
#define AIRLIGHT_AP_PREFIX        "Myco-AirLight-"

// ESP32-C3 SuperMini Pin Mapping (Aligned with Phase 1 Myco enclosure)
// Note: USB-C Serial uses native USB-CDC (GPIO18/19), so GPIO20/21 are free for UART1.
#ifndef PIN_PMS_RX
#define PIN_PMS_RX                20  // MCU RX <- PMS5003 Pin 5 (TXD, 3.3V logic)
#endif

#ifndef PIN_PMS_TX
#define PIN_PMS_TX                21  // MCU TX -> PMS5003 Pin 4 (RXD, 3.3V logic)
#endif

#ifndef PIN_LED_DATA
#define PIN_LED_DATA              4   // 12x WS2812B DIN (via 330 ohm resistor)
#endif

#ifndef PIN_BUTTON
#define PIN_BUTTON                9   // Onboard BOOT button (active-low)
#endif

#ifndef PIN_STATUS_LED
#define PIN_STATUS_LED            8   // Onboard blue LED (active-low)
#endif

#ifndef LED_COUNT
#define LED_COUNT                 12
#endif

// Timing & Sampling
#define PMS_BAUD_RATE             9600
#define SENSOR_SAMPLE_INTERVAL_MS 5000UL
#define SENSOR_STALE_TIMEOUT_MS   15000UL
#define SENSOR_WARMUP_MS          5000UL
#define LED_FRAME_INTERVAL_MS     20UL   // 50 FPS smooth breathing / blinking

// LED Power Safety (5V USB-C supply; do NOT power LED ring from 3.3V pin)
#define LED_DEFAULT_BRIGHTNESS    115    // ~45% default brightness
#define LED_MAX_POWER_MA          400    // Safe default for standard 500mA USB ports

// 24h History Ring Buffer (288 x 5-minute buckets = 24 hours)
#define HISTORY_BUCKET_SEC        300U
#define HISTORY_CAPACITY          288U

// Network Defaults
#define WIFI_CONNECT_TIMEOUT_MS   20000UL
#define WIFI_RECONNECT_INTERVAL_MS 30000UL
#define MQTT_DEFAULT_PORT         1883U
#define MQTT_DEFAULT_TOPIC_PREFIX "myco/airlight"
#define MQTT_DEFAULT_INTERVAL_SEC 30U
#define BUTTON_LONG_PRESS_MS      5000UL
