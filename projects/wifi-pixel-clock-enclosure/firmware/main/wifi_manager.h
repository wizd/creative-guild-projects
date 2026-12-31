#ifndef GUILD16_WIFI_MANAGER_H
#define GUILD16_WIFI_MANAGER_H

#include "esp_err.h"

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    char ssid[33];
    int8_t rssi;
    uint8_t authmode;
} wifi_scan_item_t;

/**
 * Initialize WiFi stack (STA or AP+STA provisioning).
 * If `force_ap` is true or no saved credentials exist, immediately launches
 * SoftAP ("GUILD16-XXXX" on 192.168.4.1) with captive portal DNS responder.
 */
esp_err_t wifi_manager_start(bool force_ap);

/**
 * Scan nearby WiFi access points (works in both STA and AP+STA modes).
 */
esp_err_t wifi_manager_scan(wifi_scan_item_t *out_items, size_t max_items, size_t *out_count);

/**
 * Save credentials and trigger asynchronous connection / reboot.
 */
esp_err_t wifi_manager_provision_and_reboot(const char *ssid, const char *password);

/**
 * Clear stored WiFi credentials and reboot into AP provisioning mode.
 */
esp_err_t wifi_manager_factory_reset_and_reboot(void);

#ifdef __cplusplus
}
#endif

#endif /* GUILD16_WIFI_MANAGER_H */
