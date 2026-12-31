// SPDX-License-Identifier: MIT
// ESP32 Bluetooth speaker: application state machine.
#include <stdlib.h>
#include <string.h>

#include "app_events.h"
#include "audio_out.h"
#include "bt_audio.h"
#include "buttons.h"
#include "esp_log.h"
#include "esp_system.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "indicators.h"
#include "oled.h"
#include "power.h"
#include "reconnect.h"
#include "screen.h"
#include "selftest.h"
#include "settings.h"
#include "volume.h"

#define TICK_MS 15
#define POWER_POLL_MS 1000
#define SCREEN_MS 100
#define VOLUME_SAVE_MS 3000
#define PAIRING_TIMEOUT_MS 120000
#define LOW_BEEP_EVERY_MS 30000

static const char *TAG = "speaker";

extern const uint8_t font_start[] asm("_binary_font_bin_start");
extern const uint8_t font_end[] asm("_binary_font_bin_end");

static screen_model_t s_ui = {.device_name = CONFIG_SPEAKER_NAME, .speaker_on = true};
static reconnect_t s_reconnect;
static battery_state_t s_battery;
static uint8_t s_peer[6];
static bool s_have_peer;
static bool s_streaming;
static uint32_t s_pairing_since;
static uint32_t s_idle_since;
static uint32_t s_volume_dirty_since;
static bool s_volume_dirty;
static uint32_t s_low_beep_at;

static void set_link(link_state_t link)
{
    if (link != s_ui.link) {
        ESP_LOGI(TAG, "link state %d -> %d", s_ui.link, link);
        s_idle_since = app_now_ms();
        s_ui.track_since_ms = s_idle_since;
    }
    s_ui.link = link;
    switch (link) {
    case LINK_CONNECTED:
        indicators_blue(&PATTERN_ON);
        bt_audio_set_visibility(false, false); // one phone at a time
        break;
    case LINK_PAIRING:
        indicators_blue(&PATTERN_PAIRING);
        bt_audio_set_visibility(true, true);
        break;
    case LINK_SEARCHING:
        indicators_blue(&PATTERN_SEARCHING);
        bt_audio_set_visibility(true, false);
        break;
    case LINK_IDLE:
        indicators_blue(&PATTERN_OFF);
        bt_audio_set_visibility(true, false);
        break;
    }
}

static void start_pairing(void)
{
    reconnect_stop(&s_reconnect);
    if (s_ui.link == LINK_CONNECTED) {
        bt_audio_disconnect(s_peer);
    }
    s_pairing_since = app_now_ms();
    indicators_beep(&BEEP_ACK);
    set_link(LINK_PAIRING);
}

static void start_searching(void)
{
    reconnect_start(&s_reconnect, app_now_ms());
    set_link(LINK_SEARCHING);
}

static void set_volume(uint8_t volume, bool from_phone)
{
    s_ui.volume = volume;
    audio_out_set_volume(volume);
    s_volume_dirty = true;
    s_volume_dirty_since = app_now_ms();
    if (!from_phone) {
        bt_audio_report_volume(volume);
    }
}

static void shut_down(void)
{
    if (s_volume_dirty) {
        settings_set_volume(s_ui.volume);
    }
    audio_out_shutdown();
    oled_off();
    indicators_blue(&PATTERN_OFF);
    indicators_red(&PATTERN_OFF);
    uint32_t start = app_now_ms();
    indicators_beep(&BEEP_SHUTDOWN);
    while (app_now_ms() - start < pattern_length(&BEEP_SHUTDOWN)) {
        indicators_tick(app_now_ms());
        vTaskDelay(pdMS_TO_TICKS(TICK_MS));
    }
    indicators_beep(&PATTERN_OFF);
    indicators_tick(app_now_ms());
    power_deep_sleep();
}

static void on_key(app_key_t key, button_event_t action)
{
    switch (key) {
    case KEY_VOLDN:
    case KEY_VOLUP:
        if (action == BTN_EVT_PRESS || action == BTN_EVT_REPEAT) {
            set_volume(volume_step(s_ui.volume, key == KEY_VOLUP ? 1 : -1), false);
        }
        break;
    case KEY_PLAY:
        if (action == BTN_EVT_LONG) {
            start_pairing();
        } else if (action == BTN_EVT_CLICK) {
            if (s_ui.link == LINK_CONNECTED) {
                bt_audio_send_key(s_ui.playing ? BT_KEY_PAUSE : BT_KEY_PLAY);
            } else if (s_have_peer) {
                start_searching();
            }
        }
        break;
    case KEY_NEXT:
        if (action == BTN_EVT_LONG) {
            s_ui.speaker_on = !s_ui.speaker_on;
            audio_out_set_speaker(s_ui.speaker_on);
            indicators_beep(&BEEP_ACK);
        } else if (action == BTN_EVT_CLICK) {
            bt_audio_send_key(BT_KEY_NEXT);
        }
        break;
    case KEY_PREV:
        if (action == BTN_EVT_CLICK) {
            bt_audio_send_key(BT_KEY_PREV);
        }
        break;
    default:
        break;
    }
}

static void on_link_down(bool lost)
{
    bool was_connected = s_ui.link == LINK_CONNECTED;
    s_streaming = false;
    s_ui.playing = false;
    s_ui.title[0] = s_ui.artist[0] = 0;
    audio_out_set_active(false);
    if (s_ui.link == LINK_PAIRING) {
        return; // the old phone was dropped on purpose
    }
    if (was_connected) {
        if (lost) {
            start_searching();
        } else {
            set_link(LINK_IDLE); // closed from the phone: wait to be called
        }
        return;
    }
    reconnect_failed(&s_reconnect, app_now_ms());
    if (!s_reconnect.active) {
        set_link(LINK_IDLE);
    }
}

static void on_event(const app_event_t *e)
{
    switch (e->id) {
    case APP_EVT_KEY:
        on_key(e->key, e->action);
        break;
    case APP_EVT_LINK_UP:
        reconnect_stop(&s_reconnect);
        memcpy(s_peer, e->bda, sizeof(s_peer));
        s_have_peer = true;
        settings_set_peer(s_peer);
        set_link(LINK_CONNECTED);
        break;
    case APP_EVT_LINK_DOWN:
        on_link_down(e->flag);
        break;
    case APP_EVT_STREAM:
        s_streaming = e->flag;
        s_ui.playing = e->flag;
        audio_out_set_active(e->flag);
        break;
    case APP_EVT_PLAYBACK:
        s_ui.playing = e->flag;
        break;
    case APP_EVT_VOLUME:
        set_volume(e->value, true);
        break;
    case APP_EVT_TITLE:
        strlcpy(s_ui.title, e->text, sizeof(s_ui.title));
        s_ui.track_since_ms = app_now_ms();
        free(e->text);
        break;
    case APP_EVT_ARTIST:
        strlcpy(s_ui.artist, e->text, sizeof(s_ui.artist));
        free(e->text);
        break;
    }
}

static void check_power(uint32_t now)
{
    power_status_t p = power_poll(now);
    if (p.state != s_battery) {
        ESP_LOGI(TAG, "battery %u mV, %u %%, state %d -> %d", p.mv, p.percent, s_battery, p.state);
        if (p.state == BATT_LOW) {
            s_low_beep_at = now;
        }
        s_battery = p.state;
    }
    s_ui.battery_percent = p.percent;
    s_ui.charging = p.state == BATT_CHARGING;
    s_ui.low_battery = p.state == BATT_LOW || p.state == BATT_CRITICAL;
    indicators_red(s_ui.low_battery ? &PATTERN_LOW_BATTERY : &PATTERN_OFF);

    if (p.state == BATT_CRITICAL) {
        ESP_LOGW(TAG, "cell empty");
        shut_down();
    }
    if (p.state == BATT_LOW && (int32_t)(now - s_low_beep_at) >= 0) {
        s_low_beep_at = now + LOW_BEEP_EVERY_MS;
        indicators_beep(&BEEP_LOW_BATTERY);
    }
}

static void on_tick(uint32_t now)
{
    if (reconnect_due(&s_reconnect, now)) {
        bt_audio_connect(s_peer);
    }
    if (s_ui.link == LINK_PAIRING && s_have_peer && now - s_pairing_since >= PAIRING_TIMEOUT_MS) {
        set_link(LINK_IDLE);
    }
    if (s_volume_dirty && now - s_volume_dirty_since >= VOLUME_SAVE_MS) {
        s_volume_dirty = false;
        settings_set_volume(s_ui.volume);
    }
    bool usb_power = s_battery == BATT_CHARGING || s_battery == BATT_FULL;
    if (s_ui.link == LINK_CONNECTED || usb_power) {
        s_idle_since = now;
    }
    if (CONFIG_SPEAKER_AUTO_OFF_MIN && now - s_idle_since >= CONFIG_SPEAKER_AUTO_OFF_MIN * 60000u) {
        ESP_LOGI(TAG, "no connection for %d min", CONFIG_SPEAKER_AUTO_OFF_MIN);
        shut_down();
    }
}

void app_main(void)
{
    settings_init();
    app_events_init();
    indicators_init();
    power_init();
    s_ui.volume = settings_get_volume();
    audio_out_init(s_ui.volume);
    buttons_init();

#if CONFIG_SPEAKER_SELFTEST
    selftest_run();
#endif

    bool have_screen = false;
    font_t font = {0};
#if CONFIG_SPEAKER_OLED
    have_screen = font_open(&font, font_start, font_end - font_start) && oled_init();
#endif

    bt_audio_init(CONFIG_SPEAKER_NAME, s_ui.volume);
    s_idle_since = app_now_ms();
    s_have_peer = settings_get_peer(s_peer);
    if (s_have_peer) {
        start_searching();
    } else {
        set_link(LINK_PAIRING);
    }
    ESP_LOGI(TAG, "running, %lu bytes heap free", (unsigned long)esp_get_free_heap_size());

    uint32_t next_power = app_now_ms();
    uint32_t next_screen = next_power;
    while (true) {
        app_event_t e;
        if (app_event_wait(&e, TICK_MS)) {
            on_event(&e);
        }
        uint32_t now = app_now_ms();
        on_tick(now);
        if ((int32_t)(now - next_power) >= 0) {
            next_power = now + POWER_POLL_MS;
            check_power(now);
        }
        if (have_screen && (int32_t)(now - next_screen) >= 0) {
            static canvas_t canvas;
            next_screen = now + SCREEN_MS;
            screen_render(&canvas, &font, &s_ui, now);
            oled_flush(&canvas);
        }
        indicators_tick(app_now_ms());
    }
}
