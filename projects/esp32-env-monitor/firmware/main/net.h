#pragma once
#include <stdbool.h>

/* Implemented by net_wifi.c, or net_sim.c for QEMU. */
void net_start(void);
bool net_up(void);       /* has an IP address on the upstream network */
bool net_ap_active(void);
const char *net_ip(void); /* AP address while only the AP is reachable */
const char *net_ssid(void);
int net_rssi(void);       /* dBm, 0 = unknown */

