#ifndef MOCK_ESP_NETIF_SNTP_H
#define MOCK_ESP_NETIF_SNTP_H

#include "esp_err.h"

typedef struct {
    int count;
    const char *servers[3];
} esp_sntp_config_t;

#define ESP_SNTP_SERVER_LIST(a, b) { (a), (b), NULL }
#define ESP_NETIF_SNTP_DEFAULT_CONFIG_MULTIPLE(n, list) { .count = (n), .servers = list }

esp_err_t esp_netif_sntp_init(const esp_sntp_config_t *config);

#endif
