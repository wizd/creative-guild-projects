#ifndef NOTIFY_MGR_H
#define NOTIFY_MGR_H

#include "esp_err.h"
#include "notify_codec.h"
#include "visitor_log.h"
#include <stdbool.h>

#ifdef __cplusplus
extern "C" {
#endif

/** Initialize NVS notification config and spawn async FreeRTOS webhook worker task. */
esp_err_t notify_mgr_init(void);

/** Copy current notification config (auth_token masked when `mask_secret` is true). */
void notify_mgr_get_config(notify_config_t *out, bool mask_secret);

/** Save updated notification config to NVS. */
esp_err_t notify_mgr_set_config(const notify_config_t *cfg);

/** Enqueue a visitor event for asynchronous HTTP/HTTPS notification delivery. */
esp_err_t notify_mgr_enqueue(const visitor_record_t *record, const char *lan_ip);

#ifdef __cplusplus
}
#endif

#endif /* NOTIFY_MGR_H */
