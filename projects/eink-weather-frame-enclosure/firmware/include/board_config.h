#ifndef DAYBREAK_BOARD_CONFIG_H
#define DAYBREAK_BOARD_CONFIG_H

#include <stdint.h>

#ifndef DAYBREAK_FW_VERSION
#define DAYBREAK_FW_VERSION "1.0.0"
#endif

// =============================================================================
// Hardware Pin Mapping — ESP32-C3 SuperMini + Waveshare 2.9" B/W/R (296x128)
// Carefully chosen to avoid ESP32-C3 strapping pins (GPIO2, GPIO8, GPIO9) on EPD
// =============================================================================

// Waveshare 2.9" e-Paper SPI & control pins
static constexpr int8_t PIN_EPD_BUSY = 1;   // Input (safe non-strapping IO)
static constexpr int8_t PIN_EPD_RST  = 3;   // Output
static constexpr int8_t PIN_EPD_SCK  = 4;   // FSPI SCK
static constexpr int8_t PIN_EPD_MOSI = 6;   // FSPI MOSI (DIN)
static constexpr int8_t PIN_EPD_CS   = 7;   // FSPI CS0
static constexpr int8_t PIN_EPD_DC   = 10;  // Output (Data/Command)

// Power & battery monitoring
// 1:2 voltage divider (e.g. 2x 200k Ohm + 100nF cap) connected to VBAT
static constexpr int8_t  PIN_VBAT_ADC  = 0;     // ADC1_CH0
static constexpr int8_t  PIN_CHRG_STAT = 5;     // Optional TP4056 CHRG (open-drain, active low)
static constexpr float   VBAT_DIVIDER_RATIO = 2.0f;
static constexpr uint16_t VBAT_UNCONNECTED_MV = 1000; // <1.0V at battery means divider not wired

// Controls & indicator
static constexpr int8_t PIN_BTN_CONFIG = 9;     // On-board BOOT button (active LOW, internal pull-up)
static constexpr int8_t PIN_STATUS_LED = 8;     // On-board LED (active LOW on SuperMini; OFF in sleep)

// Display geometry (landscape, FPC ribbon on the left matching Phase 1 enclosure)
static constexpr int16_t EPD_WIDTH  = 296;
static constexpr int16_t EPD_HEIGHT = 128;

// Default power & timing parameters
static constexpr uint16_t DEFAULT_REFRESH_MINUTES = 30;     // 30 min -> ~2+ weeks on 1000mAh LiPo
static constexpr uint16_t MIN_REFRESH_MINUTES     = 10;
static constexpr uint16_t MAX_REFRESH_MINUTES     = 360;
static constexpr uint16_t RETRY_BACKOFF_MINUTES   = 10;     // Retry sooner on transient WiFi/API failure
static constexpr uint16_t CRITICAL_SLEEP_MINUTES  = 360;    // 6h deep protection sleep at <=5% battery
static constexpr uint32_t WIFI_CONNECT_TIMEOUT_MS = 12000;  // Avoid draining battery when router is down
static constexpr uint32_t HTTP_REQUEST_TIMEOUT_MS = 10000;
static constexpr uint32_t PORTAL_TIMEOUT_MS       = 300000; // 5 min captive portal inactivity timeout
static constexpr uint32_t DOUBLE_RESET_WINDOW_MS  = 4500;   // Press enclosure reset twice within 4.5s -> AP portal

// Battery thresholds
static constexpr uint8_t BATT_LOW_WARN_PCT      = 20; // Show red low-battery icon in status bar
static constexpr uint8_t BATT_CRITICAL_PCT      = 5;  // Show full-screen charge warning & enter long sleep
static constexpr uint16_t BATT_CRITICAL_MV      = 3380;

// Default AP Portal configuration
static constexpr const char* AP_SSID_PREFIX = "Daybreak-296-";
static constexpr const char* DEFAULT_NTP_1  = "ntp.aliyun.com";
static constexpr const char* DEFAULT_NTP_2  = "pool.ntp.org";

#endif // DAYBREAK_BOARD_CONFIG_H
