#ifndef MOCK_ESP_NET_WIFI_H
#define MOCK_ESP_NET_WIFI_H

#include <stdint.h>
#include <stdbool.h>
#include "esp_err.h"

typedef const char *esp_event_base_t;
typedef void *esp_event_handler_instance_t;
typedef void (*esp_event_handler_t)(void *arg, esp_event_base_t base, int32_t id, void *data);

extern esp_event_base_t WIFI_EVENT;
extern esp_event_base_t IP_EVENT;

#define ESP_EVENT_ANY_ID          (-1)
#define WIFI_EVENT_STA_START       1
#define WIFI_EVENT_STA_DISCONNECTED 2
#define IP_EVENT_STA_GOT_IP        3

esp_err_t esp_event_loop_create_default(void);
esp_err_t esp_event_handler_instance_register(esp_event_base_t base, int32_t id,
                                              esp_event_handler_t handler, void *arg,
                                              esp_event_handler_instance_t *inst);

#endif
