// 480×320 横屏界面。只依赖 LVGL，不碰网络和硬件；只能在 UI 任务里调用。
#pragma once
#include "board.h"
#include "lvgl.h"

#define UI_WIDTH 480
#define UI_HEIGHT 320

typedef struct {
    const uint8_t *font12, *font16, *font20, *font48, *icons;
} ui_assets_t;

typedef enum { LINK_WIFI, LINK_SERVER, LINK_REFUSED, LINK_ONLINE } ui_link_t;

/** on_toggle：用户点了一条任务 */
void board_ui_init(const ui_assets_t *assets, void (*on_toggle)(int32_t task_id));
/** 按模型刷新界面。target 是正在连接的 WiFi 名或服务器地址，没有数据时显示。 */
void board_ui_update(const board_t *board, ui_link_t link, const char *target);
void board_ui_set_clock(int hour, int minute);
void board_ui_toast(const char *text);
/** 配网说明，全屏 */
void board_ui_show_setup(const char *ssid, const char *password, const char *url);
/** 触摸校准：在 (x, y) 画十字，全屏 */
void board_ui_show_target(int32_t x, int32_t y, const char *text);
/** 一句话占满全屏（保存中、重启中） */
void board_ui_show_message(const char *title, const char *detail);
/** 离开上面三种全屏画面，回到看板 */
void board_ui_show_board(void);
