#ifndef WIFI_PROV_H
#define WIFI_PROV_H

#include "esp_err.h"
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    WIFI_STATE_IDLE = 0,
    WIFI_STATE_PROVISIONING_AP,
    WIFI_STATE_CONNECTING,
    WIFI_STATE_CONNECTED,
} wifi_prov_state_t;

typedef struct {
    wifi_prov_state_t state;
    char              ssid[33];
    char              ip_addr[16];
    int8_t            rssi;
    char              ap_ssid[33];
} wifi_prov_status_t;

typedef struct {
    char    ssid[33];
    int8_t  rssi;
    uint8_t authmode;
} wifi_scan_item_t;

/** Initialize WiFi stack, load NVS credentials, connect STA or fall back to SoftAP provisioning. */
esp_err_t wifi_prov_init(void);

/** Force SoftAP provisioning mode (called on 5s button long-press or /api/wifi/reset). */
esp_err_t wifi_prov_start_ap(void);

/** Persist new STA credentials to NVS and trigger reconnection. */
esp_err_t wifi_prov_save_and_connect(const char *ssid, const char *password);

/** Clear NVS WiFi credentials and switch to SoftAP provisioning. */
esp_err_t wifi_prov_reset_credentials(void);

/** Scan nearby WiFi APs. Returns count written into `items` (up to `max_items`). */
size_t wifi_prov_scan(wifi_scan_item_t *items, size_t max_items);

/** Copy current WiFi status snapshot. */
void wifi_prov_get_status(wifi_prov_status_t *out);

#ifdef __cplusplus
}
#endif

#endif /* WIFI_PROV_H */
