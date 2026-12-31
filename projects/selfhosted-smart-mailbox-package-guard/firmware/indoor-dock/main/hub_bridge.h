#ifndef MAILGUARD_HUB_BRIDGE_H
#define MAILGUARD_HUB_BRIDGE_H

#include "mailguard_protocol.h"
#include <stdbool.h>

bool mg_hub_bridge_forward_telemetry(const char *device_id, const mg_telemetry_t *msg);
bool mg_hub_bridge_send_ack(const char *dock_id, const char *device_id);

#endif /* MAILGUARD_HUB_BRIDGE_H */
