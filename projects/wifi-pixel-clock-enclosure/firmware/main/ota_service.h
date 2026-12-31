#ifndef GUILD16_OTA_SERVICE_H
#define GUILD16_OTA_SERVICE_H

#include "esp_err.h"
#include "esp_http_server.h"

#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

/** Confirm newly booted OTA image is healthy and cancel automatic bootloader rollback. */
void ota_service_mark_app_valid(void);

/** Return running partition label (e.g. "ota_0" / "ota_1") and firmware version string. */
void ota_service_get_info(char *slot_out, size_t slot_cap, char *ver_out, size_t ver_cap);

/** Streaming binary firmware upload handler for POST /api/ota. */
esp_err_t ota_service_handle_upload(httpd_req_t *req);

/** Start asynchronous OTA pull from an HTTP/HTTPS URL (POST /api/ota/url). */
esp_err_t ota_service_start_url_update(const char *url);

#ifdef __cplusplus
}
#endif

#endif /* GUILD16_OTA_SERVICE_H */
