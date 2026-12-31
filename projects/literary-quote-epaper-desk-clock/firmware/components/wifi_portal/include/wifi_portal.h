#ifndef QUOTECLOCK_WIFI_PORTAL_H
#define QUOTECLOCK_WIFI_PORTAL_H

#include "rtc_ds3231.h"
#include <stdbool.h>

/* Connect STA WiFi briefly (<= 10 s), sync SNTP time, update DS3231 RTC, and disconnect. */
bool qc_wifi_ntp_sync_and_update_rtc(const char *ssid, const char *pass, const char *ntp_host, const char *tz_posix);

/* Start SoftAP "QuoteClock-Setup" + Captive Portal DNS hijack + HTTP REST API (port 80). */
int qc_portal_start_captive_ap(void);

#endif
