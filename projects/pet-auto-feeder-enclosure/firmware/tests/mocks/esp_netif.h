#ifndef MOCK_ESP_NETIF_H
#define MOCK_ESP_NETIF_H

#include <stdint.h>
#include "esp_err.h"

typedef void esp_netif_t;

typedef struct {
    uint32_t addr;
} esp_ip4_addr_t;

typedef struct {
    esp_ip4_addr_t ip;
} esp_netif_ip_info_t;

typedef struct {
    esp_netif_ip_info_t ip_info;
} ip_event_got_ip_t;

#define IPSTR "%u.%u.%u.%u"
#define IP2STR(ipaddr) \
    (unsigned)((ipaddr)->addr & 0xffU), \
    (unsigned)(((ipaddr)->addr >> 8) & 0xffU), \
    (unsigned)(((ipaddr)->addr >> 16) & 0xffU), \
    (unsigned)(((ipaddr)->addr >> 24) & 0xffU)

esp_err_t    esp_netif_init(void);
esp_netif_t *esp_netif_create_default_wifi_sta(void);
esp_netif_t *esp_netif_create_default_wifi_ap(void);
esp_err_t    esp_netif_get_ip_info(esp_netif_t *netif, esp_netif_ip_info_t *info);

#endif
