#ifndef AIRTALLY_ENGINE_H
#define AIRTALLY_ENGINE_H

#include <stdbool.h>
#include <stdint.h>
#include "obs_ws_v5.h"
#include "vmix_proto.h"

#ifdef __cplusplus
extern "C" {
#endif

#define AIRTALLY_FRONT_LEDS 6
#define AIRTALLY_REAR_LEDS  2
#define AIRTALLY_TOTAL_LEDS (AIRTALLY_FRONT_LEDS + AIRTALLY_REAR_LEDS)

#define AIRTALLY_LOW_BATT_MV       3450u
#define AIRTALLY_CRIT_BATT_MV      3300u
#define AIRTALLY_FULL_BATT_MV      4200u
#define AIRTALLY_REAR_MAX_CHANNEL  64u  /* Hard operator eye-comfort cap */

typedef enum {
    TALLY_STATE_IDLE = 0,
    TALLY_STATE_MUTE_ALERT,
    TALLY_STATE_RECORDING,
    TALLY_STATE_PREVIEW,
    TALLY_STATE_PROGRAM
} tally_state_t;

typedef enum {
    BTN_EVENT_NONE = 0,
    BTN_EVENT_BRIGHTNESS_STEP,
    BTN_EVENT_SELF_TEST,
    BTN_EVENT_WIFI_PROVISION
} tally_btn_event_t;

typedef struct {
    uint8_t r;
    uint8_t g;
    uint8_t b;
} tally_rgb_t;

typedef struct {
    uint8_t camera_slot;          /* 1..8 (CAM1..CAM8) */
    char scene_pattern[64];       /* Substring match against OBS scene name, e.g. "CAM1" */
    uint8_t front_brightness_pct; /* 25, 50, 75, 100 */
    uint8_t rear_ratio_pct;       /* Default 25% of front, capped by AIRTALLY_REAR_MAX_CHANNEL */
    bool standby_rear_dot;        /* Show subtle dim standby indicator on rear LED when idle */
} tally_config_t;

typedef struct {
    uint16_t voltage_mv;
    uint8_t soc_pct;
    bool low_battery;
    bool charging;
} tally_battery_t;

void tally_config_default(tally_config_t *cfg, uint8_t camera_slot);

/** Convert raw 12-bit ADC millivolts (after 2:1 divider) into battery telemetry. */
void tally_battery_from_adc_mv(uint16_t adc_pin_mv, bool charging, tally_battery_t *out_bat);

/** Resolve priority tally state from OBS Studio WebSocket v5 state. */
tally_state_t tally_resolve_from_obs(const tally_config_t *cfg, const obs_studio_state_t *obs);

/** Resolve priority tally state from vMix state. */
tally_state_t tally_resolve_from_vmix(const tally_config_t *cfg, const vmix_state_t *vmix);

/**
 * Render all 8 dual-sided WS2812B-2020 LEDs:
 *   leds[0..5] = Front talent array (high visibility)
 *   leds[6..7] = Rear camera-operator array (low-glare capped, low-battery heartbeat overlay)
 */
void tally_render_leds(
    tally_state_t state,
    const tally_config_t *cfg,
    const tally_battery_t *bat,
    uint32_t tick_ms,
    tally_rgb_t leds[AIRTALLY_TOTAL_LEDS]
);

/** Cycle brightness: 25 -> 50 -> 75 -> 100 -> 25 */
uint8_t tally_cycle_brightness(uint8_t current_pct);

/** Classify physical button press duration & tap count into action event. */
tally_btn_event_t tally_classify_button(uint32_t press_duration_ms, uint8_t tap_count);

#ifdef __cplusplus
}
#endif

#endif /* AIRTALLY_ENGINE_H */
