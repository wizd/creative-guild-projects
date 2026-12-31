#pragma once
#include <stdbool.h>
#include "sample.h"

void mqtt_start(void); /* no-op without a broker URI */
bool mqtt_up(void);
bool mqtt_publish(const sample_t *s); /* false when not connected */
