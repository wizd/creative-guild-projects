// What the web server may ask of the main loop. All timer state stays in main.c.
#pragma once
#include <stdbool.h>
#include "net.h"
#include "pomo_settings.h"
#include "pomo_ui.h"

typedef enum { APP_PRESS, APP_SWITCH, APP_ROTATE, APP_SETTINGS, APP_TOUCH } app_command_id_t;

typedef struct {
    app_command_id_t id;
    int steps;           // APP_ROTATE
    settings_t settings; // APP_SETTINGS
} app_command_t;

typedef struct {
    ui_model_t model;
    int battery_mv;
    uint8_t screen[UI_BYTES]; // exactly what the OLED shows
} app_snapshot_t;

bool app_send(const app_command_t *command);
void app_get_snapshot(app_snapshot_t *out);
void app_get_settings(settings_t *out);
