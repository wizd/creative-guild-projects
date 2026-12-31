// Settings and the setup network's password in NVS.
#pragma once
#include "pomo_settings.h"

void store_init(void);
void store_load(settings_t *s); // defaults when missing or invalid
void store_save(const settings_t *s);
void store_ap_password(char out[9]); // eight random digits, created once per device
