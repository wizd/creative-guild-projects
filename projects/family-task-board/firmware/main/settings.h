#pragma once
#include <stdbool.h>

#include "touch_calib.h"

typedef struct {
    char ssid[33];
    char password[65];
    char server[129];  // http(s)://主机[:端口]
    char token[129];
} settings_t;

void settings_init(void);
/** 没有配置过返回 false */
bool settings_load(settings_t *out);
void settings_save(const settings_t *s);
bool settings_load_touch(touch_matrix_t *out);
void settings_save_touch(const touch_matrix_t *m);
/** 清除全部配置和校准 */
void settings_erase(void);
