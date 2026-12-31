#ifndef AW9523_IO_H
#define AW9523_IO_H

#include "esp_err.h"
#include "ring_led.h"
#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/**
 * Initialize AW9523B on shared I2C0 bus (after camera_mgr initializes SCCB/I2C0).
 * Configures Port 0 (P0_0..P0_7) as 8-ch constant-current LED drivers for the
 * Ø23mm ring LEDs, and Port 1 (P1_0=BTN input, P1_1=PIR input, P1_2=AMP_SD output).
 */
esp_err_t aw9523_io_init(void);

/** Returns true if AW9523B responded with valid chip ID (0x23). */
bool aw9523_io_is_present(void);

/** Read debouncing raw inputs: btn_pressed=true when P1_0 is LOW; pir_active=true when P1_1 is HIGH. */
esp_err_t aw9523_io_read_inputs(bool *btn_pressed, bool *pir_active);

/** Enable/disable MAX98357A speaker amp via P1_2 (AMP_SD_MODE). */
esp_err_t aw9523_io_set_amp_enable(bool enable);

/** Write 8-bit constant-current brightness levels to P0_0..P0_7. */
esp_err_t aw9523_io_set_ring_leds(const uint8_t levels[RING_LED_COUNT]);

#ifdef __cplusplus
}
#endif

#endif /* AW9523_IO_H */
