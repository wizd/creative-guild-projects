// Wi-Fi station with a setup access point as fallback, plus NTP.
#pragma once
#include "pomo_settings.h"
#include "pomo_ui.h"

typedef struct {
    ui_net_t state;
    char ip[16];         // address to open in a browser, "" if none
    char ap_ssid[20];    // set while the setup network is up
    char ap_password[9];
} net_info_t;

void net_start(const settings_t *settings);
void net_get_info(net_info_t *out);
void net_stop(void); // before deep sleep
