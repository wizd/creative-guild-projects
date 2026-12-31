#ifndef GUILD16_NTP_SERVICE_H
#define GUILD16_NTP_SERVICE_H

#include "clock_types.h"
#include "esp_err.h"

#ifdef __cplusplus
extern "C" {
#endif

/** Start ESP-IDF 5.x SNTP client with primary + fallback servers and POSIX TZ. */
esp_err_t ntp_service_start(void);

/** Apply updated POSIX TZ string and optional NTP server hostname at runtime. */
void ntp_service_apply_config(const clock_config_t *cfg);

/** Trigger an immediate SNTP resynchronization. */
void ntp_service_force_sync(void);

/** Read current local wall-clock time into `out_time`. */
void ntp_service_get_time(clock_time_t *out_time);

#ifdef __cplusplus
}
#endif

#endif /* GUILD16_NTP_SERVICE_H */
