/*
 * QuadMic USB — Hardware Abstraction Layer (ESP-IDF v5.x)
 * Covers I2S Audio, MAX97220 SHDN, TTP223 Tap-to-Mute, EC11 Encoder, 12x WS2812B Ring.
 * MIT License — Copyright (c) 2026 Creative Guild Contributors
 */

#ifndef QUADMIC_HAL_H
#define QUADMIC_HAL_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "quadmic_protocol.h"

#ifdef __cplusplus
extern "C" {
#endif

int  quadmic_hal_init(void);
void quadmic_hal_set_led_power(bool enable_after_usb_enum);
void quadmic_hal_set_hp_amp_enable(bool enable);
void quadmic_hal_update_rgb_ring(bool muted, const quadmic_device_ui_t *ui, float out_rms_dbfs);
int32_t quadmic_hal_read_encoder_delta(void);
bool quadmic_hal_poll_touch_mute_edge(void);
bool quadmic_hal_is_analog_preamp_mode(void);
size_t quadmic_hal_i2s_read_stereo_f32(float *ch0, float *ch1, size_t max_frames);
void quadmic_hal_i2s_write_monitor_f32(const float *left, const float *right, size_t frames);

#ifdef __cplusplus
}
#endif

#endif /* QUADMIC_HAL_H */
