#ifndef VOICECANVAS_EPD_7IN3_SPECTRA6_H
#define VOICECANVAS_EPD_7IN3_SPECTRA6_H

#include <stddef.h>
#include <stdint.h>
#include "esp_err.h"

/**
 * 7.3" 800x480 6-Color Spectra 6 E-Paper SPI Driver (Waveshare 7.3inch e-Paper (E) class).
 * Drives the panel directly through the VoiceCanvas mainboard 24-pin FPC + boost circuit
 * with high-side power gating (Q1 on GPIO15) for 0 uA deep-sleep leakage.
 */
esp_err_t epd_init_and_power_on(void);
esp_err_t epd_display_packed_frame(const uint8_t *packed_4bit_pixels, size_t len_bytes);
void epd_deep_sleep_and_power_off(void);

#endif /* VOICECANVAS_EPD_7IN3_SPECTRA6_H */
