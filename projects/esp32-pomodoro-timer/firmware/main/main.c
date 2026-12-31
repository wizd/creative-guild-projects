// Main loop: a 10 ms tick that owns the timer and connects inputs, screen, ring and buzzer.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#include "app.h"
#include "board.h"
#include "display.h"
#include "esp_attr.h"
#include "esp_log.h"
#include "esp_sleep.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "pomo_input.h"
#include "pomo_leds.h"
#include "pomo_melody.h"
#include "ring.h"
#include "store.h"
#include "web.h"

#define INFO_PAGE_MS 10000
#define LOW_BATTERY_MV 3300
#define BATTERY_PERIOD_MS 10000
#define SLEEP_MAGIC 0x504F4D4FU

static const char *TAG = "pomodoro";

// Survives deep sleep, so a paused session continues where it was.
static RTC_DATA_ATTR struct { uint32_t magic; pomo_t timer; } saved;

static QueueHandle_t commands;
static SemaphoreHandle_t mutex; // guards snapshot and settings, both read by the web server
static app_snapshot_t snapshot;
static settings_t settings;

static pomo_t timer;
static melody_t melody;
static int64_t last_activity, info_until, flash_until, restart_at;
static rgb_t flash_color;
static bool plan_dirty;

bool app_send(const app_command_t *command)
{
    return xQueueSend(commands, command, pdMS_TO_TICKS(100)) == pdTRUE;
}

void app_get_snapshot(app_snapshot_t *out)
{
    xSemaphoreTake(mutex, portMAX_DELAY);
    *out = snapshot;
    xSemaphoreGive(mutex);
}

void app_get_settings(settings_t *out)
{
    xSemaphoreTake(mutex, portMAX_DELAY);
    *out = settings;
    xSemaphoreGive(mutex);
}

static int64_t now_ms(void)
{
    return esp_timer_get_time() / 1000;
}

static void play(melody_id_t id, int64_t now)
{
    melody_start(&melody, id, now);
    board_tone(melody.hz, settings.volume);
}

// Any deliberate input silences the alarm.
static void touch(int64_t now)
{
    last_activity = now;
    if (flash_until) {
        flash_until = 0;
        melody_stop(&melody);
        board_tone(0, 0);
    }
}

static void press(int64_t now)
{
    if (plan_dirty) { // the knob position is worth keeping, but only write flash once it settled
        plan_dirty = false;
        store_save(&settings);
    }
    pomo_press(&timer, now);
    play(MELODY_CLICK, now);
}

static void rotate(int steps)
{
    if (pomo_rotate(&timer, steps)) {
        xSemaphoreTake(mutex, portMAX_DELAY);
        settings.plan = timer.plan;
        xSemaphoreGive(mutex);
        plan_dirty = true;
    }
}

static void apply_settings(const settings_t *next, int64_t now)
{
    bool restart = strcmp(settings.ssid, next->ssid) || strcmp(settings.password, next->password) ||
                   strcmp(settings.ntp, next->ntp);
    xSemaphoreTake(mutex, portMAX_DELAY);
    settings = *next;
    xSemaphoreGive(mutex);
    plan_dirty = false;
    store_save(&settings);
    pomo_set_plan(&timer, &settings.plan);
    setenv("TZ", settings.tz, 1);
    tzset();
    if (restart)
        restart_at = now + 1000; // let the HTTP reply out first
}

static void handle_command(const app_command_t *c, int64_t now)
{
    touch(now);
    if (c->id == APP_PRESS || c->id == APP_SWITCH || c->id == APP_ROTATE)
        info_until = 0; // show what the command does
    switch (c->id) {
    case APP_PRESS: press(now); break;
    case APP_SWITCH: pomo_switch(&timer); break;
    case APP_ROTATE: rotate(c->steps); break;
    case APP_SETTINGS: apply_settings(&c->settings, now); break;
    case APP_TOUCH: break;
    }
}

static void handle_button(button_event_t event, int64_t now)
{
    touch(now);
    if (event == BUTTON_CLICK) {
        if (info_until)
            info_until = 0;
        else
            press(now);
    } else if (event == BUTTON_LONG) {
        info_until = 0;
        pomo_switch(&timer);
        play(MELODY_CLICK, now);
    } else if (event == BUTTON_RESET) {
        ESP_LOGW(TAG, "forgetting Wi-Fi settings");
        settings_t next = settings;
        next.ssid[0] = next.password[0] = 0;
        apply_settings(&next, now);
        restart_at = now + 1000;
    }
}

static void phase_finished(pomo_phase_t phase, int64_t now)
{
    ESP_LOGI(TAG, "phase %d finished, next is %d (round %d/%d)", phase, timer.phase, timer.round, timer.plan.rounds);
    last_activity = now;
    flash_until = now + 5000;
    flash_color = progress_color(phase == POMO_WORK ? 1000 : 0); // red: stop working, green: go
    play(phase == POMO_WORK ? MELODY_WORK_DONE : MELODY_BREAK_DONE, now);
}

static void render_info(uint8_t *screen, int battery_mv)
{
    net_info_t net;
    net_get_info(&net);
    char line[4][32];
    const char *lines[5];
    if (net.state == UI_NET_SETUP) {
        snprintf(line[0], sizeof line[0], "%s", net.ap_ssid);
        snprintf(line[1], sizeof line[1], "pass %s", net.ap_password);
        snprintf(line[2], sizeof line[2], "http://%s", net.ip);
        lines[0] = "Join this WiFi:", lines[1] = line[0], lines[2] = line[1], lines[3] = "then open", lines[4] = line[2];
        ui_render_text(screen, "WIFI SETUP", lines, 5);
        return;
    }
    snprintf(line[0], sizeof line[0], "%.21s", settings.ssid[0] ? settings.ssid : "no WiFi");
    snprintf(line[1], sizeof line[1], net.ip[0] ? "http://%s" : "connecting...", net.ip);
    if (battery_mv > 0)
        snprintf(line[2], sizeof line[2], "Battery %d.%02dV %d%%", battery_mv / 1000, battery_mv % 1000 / 10,
                 board_battery_pct(battery_mv));
    else
        snprintf(line[2], sizeof line[2], "Battery --");
    snprintf(line[3], sizeof line[3], "%u-%u-%u min x%u", timer.plan.minutes[0], timer.plan.minutes[1],
             timer.plan.minutes[2], timer.plan.rounds);
    for (int i = 0; i < 4; i++)
        lines[i] = line[i];
    ui_render_text(screen, "INFO", lines, 4);
}

static void render(int64_t now, int battery_mv)
{
    static uint8_t shown[UI_BYTES];
    uint8_t screen[UI_BYTES];
    net_info_t net;
    net_get_info(&net);
    ui_model_t model = {
        .phase = timer.phase, .run = timer.run, .round = timer.round, .rounds = timer.plan.rounds,
        .remaining_ms = pomo_remaining(&timer, now), .permille = pomo_permille(&timer, now),
        .hour = -1, .battery_pct = board_battery_pct(battery_mv), .net = net.state,
    };
    time_t wall = time(NULL);
    if (wall > 1700000000) {
        struct tm local;
        localtime_r(&wall, &local);
        model.hour = local.tm_hour;
        model.minute = local.tm_min;
    }
    if (info_until)
        render_info(screen, battery_mv);
    else
        ui_render(screen, &model);

    xSemaphoreTake(mutex, portMAX_DELAY);
    snapshot.model = model;
    snapshot.battery_mv = battery_mv;
    memcpy(snapshot.screen, screen, sizeof screen);
    xSemaphoreGive(mutex);
    if (memcmp(shown, screen, sizeof screen)) {
        memcpy(shown, screen, sizeof screen);
        display_flush(shown);
    }
}

static void render_ring(int64_t now)
{
    rgb_t pixels[RING_LEDS];
    if (now < flash_until)
        ring_flash(pixels, flash_color, settings.brightness, now);
    else
        ring_render(pixels, timer.run, pomo_permille(&timer, now), settings.brightness, now);
    ring_show(pixels);
}

static void go_to_sleep(int64_t now)
{
    ESP_LOGI(TAG, "deep sleep, press the knob to wake up");
    pomo_pause(&timer, now);
    if (plan_dirty)
        store_save(&settings);
    saved.magic = SLEEP_MAGIC;
    saved.timer = timer;
    ring_off();
    display_off();
    net_stop();
    board_deep_sleep();
}

static void low_battery(int64_t now)
{
    static uint8_t screen[UI_BYTES];
    const char *lines[] = {"Battery is empty.", "", "Plug in USB-C, then", "press the knob."};
    ui_render_text(screen, "LOW BATTERY", lines, 4);
    display_flush(screen);
    vTaskDelay(pdMS_TO_TICKS(3000));
    go_to_sleep(now);
}

void app_main(void)
{
    mutex = xSemaphoreCreateMutex();
    commands = xQueueCreate(4, sizeof(app_command_t));
    store_init();
    store_load(&settings);
    setenv("TZ", settings.tz, 1);
    tzset();

    bool resumed = esp_reset_reason() == ESP_RST_DEEPSLEEP && saved.magic == SLEEP_MAGIC;
    if (resumed)
        timer = saved.timer;
    else
        pomo_init(&timer, &settings.plan, CONFIG_POMO_MINUTE_MS);
    saved.magic = 0;

    board_init();
    display_init();
    ring_init();
    net_start(&settings);
    web_start();
    ESP_LOGI(TAG, "ready%s, heap %lu", resumed ? " (resumed from sleep)" : "", (unsigned long)esp_get_free_heap_size());

    button_t button;
    int64_t now = now_ms(), next_battery = 0, next_screen = 0, next_ring = 0;
    int battery_mv = -1, low_count = 0;
    button_init(&button, board_button(), now);
    last_activity = now;
    if (!settings.ssid[0] && !resumed)
        info_until = now + 60000; // first start: show how to connect

    TickType_t wake = xTaskGetTickCount();
    while (true) {
        now = now_ms();

        bool pressed = board_button();
        int steps = board_take_knob();
        if (steps) {
            touch(now);
            if (pressed) { // hold and turn: info page
                button_consume(&button);
                info_until = steps > 0 ? now + INFO_PAGE_MS : 0;
            } else {
                info_until = 0;
                rotate(steps);
            }
        }
        button_event_t event = button_poll(&button, pressed, now);
        if (event != BUTTON_NONE)
            handle_button(event, now);
        app_command_t command;
        while (xQueueReceive(commands, &command, 0) == pdTRUE)
            handle_command(&command, now);

        pomo_phase_t finished;
        if (pomo_tick(&timer, now, &finished))
            phase_finished(finished, now);
        if (melody_tick(&melody, now))
            board_tone(melody.hz, settings.volume);
        if (info_until && now >= info_until)
            info_until = 0;
        if (flash_until && now >= flash_until && !melody_playing(&melody))
            flash_until = 0;

        if (now >= next_battery) {
            next_battery = now + BATTERY_PERIOD_MS;
            battery_mv = board_battery_mv();
            low_count = battery_mv > 0 && battery_mv < LOW_BATTERY_MV ? low_count + 1 : 0;
        }
        if (now >= next_ring) {
            next_ring = now + 50;
            render_ring(now);
        }
        if (now >= next_screen) {
            next_screen = now + 100;
            render(now, battery_mv);
        }

        if (restart_at && now >= restart_at)
            esp_restart();
        if (low_count >= 3)
            low_battery(now);
        if (timer.run != POMO_RUNNING && now - last_activity >= CONFIG_POMO_IDLE_SLEEP_S * 1000LL)
            go_to_sleep(now);
        vTaskDelayUntil(&wake, pdMS_TO_TICKS(10));
    }
}
