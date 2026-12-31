#ifndef WIFI_NTP_H
#define WIFI_NTP_H

#include "aquarium_ctrl.h"
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Initialize WiFi (STA from NVS or fallback SoftAP provisioning) and SNTP */
aqua_err_t aqua_wifi_ntp_init(aqua_net_status_t *net_status);

/* Save new WiFi credentials to NVS and trigger STA reconnect */
aqua_err_t aqua_wifi_save_credentials(const char *ssid, const char *password);

/* Clear stored WiFi credentials and switch into provisioning SoftAP mode */
aqua_err_t aqua_wifi_reset_provisioning(void);

/* Refresh net_status struct (RSSI, IP, NTP synced flag) */
void aqua_wifi_ntp_poll(aqua_net_status_t *net_status);

/* Query wall-clock time (returns true when NTP synced / valid >= 2024) */
bool aqua_wifi_get_localtime(uint64_t *out_epoch_s, int32_t *out_day_of_year,
                             uint16_t *out_minute_of_day);

#ifdef __cplusplus
}
#endif

#endif /* WIFI_NTP_H */
