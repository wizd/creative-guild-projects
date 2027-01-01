#ifndef AIRTALLY_BOARD_H
#define AIRTALLY_BOARD_H

#include <stdbool.h>
#include <stdint.h>
#include "tally_engine.h"

#ifdef __cplusplus
extern "C" {
#endif

/* AirTally OBS v1.0 46x36mm PCB GPIO Pinout (matches hardware/kicad/airtally-obs.kicad_sch) */
#define PIN_BAT_ADC      0   /* GPIO0 / ADC1_CH0 - 100k/100k battery divider */
#define PIN_CHG_STAT     2   /* GPIO2 - TP4056 CHRG (active low) */
#define PIN_STDBY_STAT   3   /* GPIO3 - TP4056 STDBY (active low) */
#define PIN_LED_DATA     4   /* GPIO4 - SN74LVC1T45 -> 330R -> 8x WS2812B-2020 */
#define PIN_BTN_MODE     9   /* GPIO9 - Brightness / Wi-Fi Provision tactile key */

#define AIRTALLY_UDP_DISCOVERY_PORT 44590
#define AIRTALLY_HTTP_PORT          80

typedef struct {
    char wifi_ssid[33];
    char wifi_pass[65];
    char host[64];
    uint16_t port;
    uint8_t protocol; /* 0 = OBS WS v5, 1 = vMix TCP */
    char obs_password[65];
    tally_config_t tally;
} airtally_device_cfg_t;

void airtally_led_init(void);
void airtally_led_show(const tally_rgb_t leds[AIRTALLY_TOTAL_LEDS]);

void airtally_battery_init(void);
void airtally_battery_sample(tally_battery_t *out_bat);

void airtally_nvs_load(airtally_device_cfg_t *cfg);
void airtally_nvs_save(const airtally_device_cfg_t *cfg);

void airtally_net_start(airtally_device_cfg_t *cfg, obs_ws_client_t *obs_cli, vmix_state_t *vmix_state);
void airtally_net_start_softap(void);

#ifdef __cplusplus
}
#endif

#endif /* AIRTALLY_BOARD_H */
