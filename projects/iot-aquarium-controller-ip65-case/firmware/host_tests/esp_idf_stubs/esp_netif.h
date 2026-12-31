#ifndef ESP_NETIF_H_STUB
#define ESP_NETIF_H_STUB
#include "esp_err.h"
typedef struct { uint32_t addr; } esp_ip4_addr_t;
typedef struct { esp_ip4_addr_t ip; } esp_netif_ip_info_t;
typedef struct { esp_netif_ip_info_t ip_info; } ip_event_got_ip_t;
#define IP_EVENT_STA_GOT_IP 0
#define IPSTR "%u.%u.%u.%u"
#define IP2STR(ip) (unsigned)((ip)->addr & 0xFF), (unsigned)(((ip)->addr >> 8) & 0xFF), (unsigned)(((ip)->addr >> 16) & 0xFF), (unsigned)(((ip)->addr >> 24) & 0xFF)
esp_err_t esp_netif_init(void);
void *esp_netif_create_default_wifi_sta(void);
void *esp_netif_create_default_wifi_ap(void);
#endif
