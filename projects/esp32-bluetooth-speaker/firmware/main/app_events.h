// SPDX-License-Identifier: MIT
// Everything that happens in the system reaches the main task as an app_event_t.
#pragma once
#include <stdbool.h>
#include <stdint.h>

#include "button_fsm.h"
#include "screen.h"

typedef enum {
    KEY_VOLDN = 0,
    KEY_PREV,
    KEY_PLAY,
    KEY_NEXT,
    KEY_VOLUP,
    KEY_COUNT,
} app_key_t;

typedef enum {
    APP_EVT_KEY,
    APP_EVT_LINK_UP,      // bda
    APP_EVT_LINK_DOWN,    // flag: link was lost, not closed on purpose
    APP_EVT_STREAM,       // flag: audio is streaming
    APP_EVT_PLAYBACK,     // flag: phone reports "playing"
    APP_EVT_VOLUME,       // value: absolute volume set by the phone
    APP_EVT_TITLE,        // text
    APP_EVT_ARTIST,       // text
} app_event_id_t;

typedef struct {
    app_event_id_t id;
    union {
        struct {
            app_key_t key;
            button_event_t action;
        };
        bool flag;
        uint8_t value;
        uint8_t bda[6];
        char *text; // heap copy, freed by the main task
    };
} app_event_t;

void app_events_init(void);
void app_event_post(const app_event_t *evt);
void app_event_post_text(app_event_id_t id, const uint8_t *text, int len);
bool app_event_wait(app_event_t *evt, uint32_t timeout_ms);
uint32_t app_now_ms(void);
