#ifndef WIFI_NTP_H
#define WIFI_NTP_H

#include "esp_err.h"
#include "feeder_types.h"

#ifdef __cplusplus
extern "C" {
#endif

#define WIFI_SCAN_MAX_APS 12

typedef struct {
    char   ssid[FEEDER_SSID_LEN];
    int8_t rssi;
    bool   open;
} wifi_ap_info_t;

esp_err_t wifi_ntp_init(const char *timezone);
esp_err_t wifi_ntp_connect(const char *ssid, const char *password, bool persist);
esp_err_t wifi_ntp_start_ap_portal(void);
esp_err_t wifi_ntp_reset_credentials(void);
void      wifi_ntp_set_timezone(const char *timezone);

size_t    wifi_ntp_scan(wifi_ap_info_t out[WIFI_SCAN_MAX_APS]);
void      wifi_ntp_get_status(net_status_t *out);
bool      wifi_ntp_get_local_time(struct tm *out_tm, int64_t *out_unix);

#ifdef __cplusplus
}
#endif

#endif /* WIFI_NTP_H */
