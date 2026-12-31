// SPDX-License-Identifier: MIT
// Bluetooth Classic: A2DP sink for audio, AVRCP for keys, volume and track info.
#pragma once
#include <stdbool.h>
#include <stdint.h>

typedef enum {
    BT_KEY_PLAY,
    BT_KEY_PAUSE,
    BT_KEY_NEXT,
    BT_KEY_PREV,
} bt_key_t;

void bt_audio_init(const char *name, uint8_t volume);
void bt_audio_set_visibility(bool connectable, bool discoverable);
void bt_audio_connect(const uint8_t bda[6]);
void bt_audio_disconnect(const uint8_t bda[6]);
void bt_audio_send_key(bt_key_t key);
void bt_audio_report_volume(uint8_t volume); // local change, keeps the phone slider in sync
