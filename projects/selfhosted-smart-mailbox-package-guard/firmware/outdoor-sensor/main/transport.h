#ifndef MAILGUARD_OUTDOOR_TRANSPORT_H
#define MAILGUARD_OUTDOOR_TRANSPORT_H

#include "mailguard_protocol.h"
#include <stdbool.h>

bool mg_transport_send(const char *device_id, const mg_telemetry_t *msg);

#endif /* MAILGUARD_OUTDOOR_TRANSPORT_H */
