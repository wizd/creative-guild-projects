#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "garden_types.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    char ssid[33];
    int8_t rssi;
    uint8_t authmode;
} wifi_ap_item_t;

bool wifi_mgr_init(const garden_config_t *cfg, bool force_ap);
bool wifi_mgr_connect_sta(const char *ssid, const char *pass, uint32_t timeout_ms);
bool wifi_mgr_start_softap(void);
void wifi_mgr_stop(void);
void wifi_mgr_get_status(system_telemetry_t *tel);
size_t wifi_mgr_scan(wifi_ap_item_t *out, size_t max_items);

#ifdef __cplusplus
}
#endif
