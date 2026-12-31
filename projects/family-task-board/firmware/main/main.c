// UI 任务：独占 LVGL 和看板模型。网络任务只往事件队列里投递。
#include <stdlib.h>
#include <string.h>

#include "board.h"
#include "board_ui.h"
#include "calibrate.h"
#include "esp_heap_caps.h"
#include "esp_log.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "events.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "link.h"
#include "platform.h"
#include "power.h"
#include "settings.h"
#include "setup_page.h"

#define SORT_DELAY_MS 1500  // 刚点过的行先别挪走，免得接着点错

static const char *TAG = "main";
extern const uint8_t font12_bin[] asm("_binary_font12_bin_start");
extern const uint8_t font16_bin[] asm("_binary_font16_bin_start");
extern const uint8_t font20_bin[] asm("_binary_font20_bin_start");
extern const uint8_t font48_bin[] asm("_binary_font48_bin_start");
extern const uint8_t icons_bin[] asm("_binary_icons_bin_start");

static board_t board;
static settings_t settings;
static ui_link_t link_state = LINK_WIFI;
static bool link_started, sync_requested;
static bool dirty = true, unsorted;
static uint32_t last_toggle_ms;

static uint32_t now_ms(void) { return (uint32_t)(esp_timer_get_time() / 1000); }

static void on_toggle(int32_t id)
{
    char message[96];
    if (!board_toggle(&board, id, now_ms(), message, sizeof message)) return;
    // 发送失败不用单独处理：没有 ack，超时后会还原并提示
    link_send(message);
    last_toggle_ms = now_ms();
    unsorted = dirty = true;
}

static void on_message(const char *data, size_t len)
{
    bool first = !board.synced;
    switch (board_handle(&board, data, len, now_ms())) {
    case BOARD_CHANGED:
        sync_requested = false;
        unsorted = dirty = true;
        break;
    case BOARD_NEED_SYNC:
        if (!sync_requested) sync_requested = link_send("{\"t\":\"sync\"}");
        break;
    case BOARD_BAD_MESSAGE:
        ESP_LOGE(TAG, "看不懂的消息：%.*s", (int)(len > 120 ? 120 : len), data);
        board_ui_toast("服务器版本不匹配，请更新固件");
        break;
    case BOARD_UNCHANGED:
        break;
    }
    if (first && board.synced) {
        ESP_LOGI(TAG, "首次同步：%d 条任务，开机 %lu 毫秒，内部内存剩余 %u", board.task_count, (unsigned long)now_ms(),
                 (unsigned)heap_caps_get_free_size(MALLOC_CAP_INTERNAL));
    }
}

static void on_event(const event_t *e)
{
    switch (e->type) {
    case EV_NET_UP:
        link_state = LINK_SERVER;
        if (link_started || !settings.server[0]) break;
        link_start(&settings);  // 之后由它自己重连
        link_started = true;
        break;
    case EV_NET_DOWN:
        link_state = LINK_WIFI;
        break;
    case EV_WS_UP:
        link_state = LINK_ONLINE;
        sync_requested = false;  // 服务器会主动发快照
        break;
    case EV_WS_DOWN:
    case EV_WS_REFUSED:
        if (link_state != LINK_WIFI) link_state = e->type == EV_WS_DOWN ? LINK_SERVER : LINK_REFUSED;
        break;
    case EV_WS_MESSAGE:
        on_message(e->data, e->len);
        free(e->data);
        break;
    case EV_SETUP_ACTIVITY:
        lv_display_trigger_activity(NULL);
        break;
    case EV_SETUP_SAVED:
        board_ui_show_message("已保存", "正在重启");
        lv_refr_now(NULL);
        vTaskDelay(pdMS_TO_TICKS(1500));  // 让手机收完页面
        esp_restart();
    }
    dirty = true;
}

static void refresh(void)
{
    uint32_t now = now_ms();
    if (board_expire(&board, now)) unsorted = dirty = true;
    if (board.notice[0]) {
        board_ui_toast(board.notice);
        board.notice[0] = 0;
    }
    if (unsorted && now - last_toggle_ms >= SORT_DELAY_MS) {
        board_sort(&board);
        unsorted = false;
        dirty = true;
    }
    if (dirty) {
        board_ui_update(&board, link_state, link_state == LINK_WIFI ? settings.ssid : settings.server);
        dirty = false;
    }
    int hour, minute;
    if (board_clock(&board, now, &hour, &minute)) board_ui_set_clock(hour, minute);
}

static uint32_t tick(void) { return now_ms(); }

static void start_setup(void)
{
    char ssid[33], password[65], url[64];
    platform_net_start_setup(ssid, password, url);
    setup_page_start();
    board_ui_show_setup(ssid, password, url);
    ESP_LOGI(TAG, "等待配网：热点 %s，打开 %s", ssid, url);
}

void app_main(void)
{
    power_init();
    events_init();
    settings_init();
    board_init(&board);

    lv_init();
    lv_tick_set_cb(tick);
    platform_display_init();
    const ui_assets_t assets = {font12_bin, font16_bin, font20_bin, font48_bin, icons_bin};
    board_ui_init(&assets, on_toggle);

    if (platform_touch_needs_calibration()) {
        touch_matrix_t matrix;
        if (!settings_load_touch(&matrix)) {
            calibrate_run(&matrix);
            settings_save_touch(&matrix);
        }
        platform_touch_set_matrix(&matrix);
    }

    if (settings_load(&settings)) platform_net_start(&settings);
    else start_setup();

    while (true) {
        refresh();
        uint32_t wait = lv_timer_handler();
        event_t e;
        if (events_receive(&e, wait < 20 ? wait : 20)) {
            on_event(&e);
            while (events_receive(&e, 0)) on_event(&e);
        }
        if (power_button_held(now_ms())) {
            ESP_LOGW(TAG, "清除配置并重启");
            settings_erase();
            esp_restart();
        }
        if (lv_display_get_inactive_time(NULL) > CONFIG_BOARD_SLEEP_AFTER_SECONDS * 1000u) {
            link_stop();
            power_sleep();
        }
    }
}
