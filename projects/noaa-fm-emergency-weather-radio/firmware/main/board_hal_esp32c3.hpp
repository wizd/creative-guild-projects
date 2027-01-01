#pragma once

#include <cstdint>
#include "band_tuner.h"
#include "radio_scanner.h"

namespace solaralert {

/* Pin map synchronized with hardware/kicad/solaralert-radio.kicad_sch */
constexpr int PIN_NTC_SENSE       = 0;
constexpr int PIN_VBAT_SENSE      = 1;
constexpr int PIN_AUDIO_ALERT_ADC = 2;
constexpr int PIN_AMP_SHDN_N      = 3;
constexpr int PIN_I2C_SDA         = 4;
constexpr int PIN_I2C_SCL         = 5;
constexpr int PIN_RADIO_RST_N     = 6;
constexpr int PIN_LED_SPOT_PWM    = 7;
constexpr int PIN_LED_SOS_RED     = 8;
constexpr int PIN_BTN_SOS_BOOT    = 9;
constexpr int PIN_LED_SOS_WHT     = 10;
constexpr int PIN_ENC_A           = 20;
constexpr int PIN_ENC_B           = 21;

constexpr uint8_t I2C_ADDR_SI4735 = 0x11; /* FM/AM/SW receiver (SEN=LOW) */
constexpr uint8_t I2C_ADDR_SI4707 = 0x63; /* NOAA WB receiver (SEN=HIGH) */
constexpr uint8_t I2C_ADDR_OLED   = 0x3C; /* SSD1306 128x64 monochrome OLED */

class BoardHal {
public:
    void init();
    bool tune_hardware(sa_band_t band, uint32_t freq_khz);
    bool probe_signal(sa_band_t band, uint32_t freq_khz, sa_signal_metrics_t *out);
    void set_speaker_enabled(bool enabled);
    void set_oled_enabled(bool enabled);
    void set_sos_outputs(bool audio_on, bool red_led, bool white_led, uint8_t spotlight_pct);
    uint16_t read_vbat_mv();
    int16_t read_ntc_temp_c();
    void read_audio_alert_frame(int16_t *pcm_out, size_t count);
    bool is_sos_button_pressed();
};

} // namespace solaralert
