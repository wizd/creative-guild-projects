#pragma once
#include "state.h"
/* Synthetic readings for QEMU: a day/night cycle plus noise. t = seconds of simulated time. */
void sim_sample(state_t *s, uint32_t t);
