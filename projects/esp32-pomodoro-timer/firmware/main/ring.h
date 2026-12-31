// WS2812B ring driver (RMT) with a switched supply.
#pragma once
#include "pomo_leds.h"

void ring_init(void);
void ring_show(const rgb_t pixels[RING_LEDS]);
void ring_off(void); // cuts the supply, the pixels draw about 0.6 mA each even when dark
