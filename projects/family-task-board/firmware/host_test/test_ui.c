// 在 PC 上运行真实的界面代码：模拟触摸、检查行为，并把画面存成 PPM
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "board_ui.h"

static uint8_t frame[UI_WIDTH * UI_HEIGHT * 3];
static uint8_t buffer[UI_WIDTH * 40 * 3];  // 与固件一样分块渲染
static lv_point_t finger;
static bool touching;
static uint32_t now_ms = 1000;
static int32_t toggled;
static int toggles;
static board_t b;
static const char *out_dir;

static uint8_t *load(const char *dir, const char *name)
{
    char path[512];
    snprintf(path, sizeof path, "%s/%s", dir, name);
    FILE *f = fopen(path, "rb");
    assert(f);
    fseek(f, 0, SEEK_END);
    long n = ftell(f);
    rewind(f);
    uint8_t *p = malloc(n + 1);
    assert(fread(p, 1, n, f) == (size_t)n);
    p[n] = 0;
    fclose(f);
    return p;
}

static void flush(lv_display_t *d, const lv_area_t *a, uint8_t *px)
{
    int w = lv_area_get_width(a) * 3;
    for (int y = a->y1; y <= a->y2; y++, px += w) memcpy(frame + (y * UI_WIDTH + a->x1) * 3, px, w);
    lv_display_flush_ready(d);
}

static void read_touch(lv_indev_t *i, lv_indev_data_t *d)
{
    (void)i;
    d->point = finger;
    d->state = touching ? LV_INDEV_STATE_PRESSED : LV_INDEV_STATE_RELEASED;
}

static void run(int ms)
{
    for (int t = 0; t < ms; t += 5) {
        now_ms += 5;
        lv_tick_inc(5);
        lv_timer_handler();
    }
}

static void drag(int x0, int y0, int x1, int y1)
{
    touching = true;
    for (int i = 0; i <= 10; i++) {
        finger = (lv_point_t){x0 + (x1 - x0) * i / 10, y0 + (y1 - y0) * i / 10};
        run(20);
    }
    touching = false;
    run(400);
}

static void shot(const char *name)
{
    run(100);
    char path[512];
    snprintf(path, sizeof path, "%s/%s.ppm", out_dir, name);
    FILE *f = fopen(path, "wb");
    assert(f);
    fprintf(f, "P6 %d %d 255\n", UI_WIDTH, UI_HEIGHT);
    for (size_t i = 0; i < sizeof frame; i += 3) {
        uint8_t rgb[3] = {frame[i + 2], frame[i + 1], frame[i]};
        fwrite(rgb, 1, 3, f);
    }
    fclose(f);
}

static void on_toggle(int32_t id)
{
    toggled = id;
    toggles++;
    char msg[128];
    board_toggle(&b, id, now_ms, msg, sizeof msg);
    board_ui_update(&b, LINK_ONLINE, "");
}

static bool same_as(const uint8_t *before) { return memcmp(before, frame, sizeof frame) == 0; }

int main(int argc, char **argv)
{
    assert(argc == 2);
    out_dir = argv[1];
    lv_init();
    lv_display_t *d = lv_display_create(UI_WIDTH, UI_HEIGHT);
    lv_display_set_color_format(d, LV_COLOR_FORMAT_RGB888);
    lv_display_set_buffers(d, buffer, NULL, sizeof buffer, LV_DISPLAY_RENDER_MODE_PARTIAL);
    lv_display_set_flush_cb(d, flush);
    lv_indev_t *in = lv_indev_create();
    lv_indev_set_type(in, LV_INDEV_TYPE_POINTER);
    lv_indev_set_read_cb(in, read_touch);

    ui_assets_t a = {load(ASSETS, "font12.bin"), load(ASSETS, "font16.bin"), load(ASSETS, "font20.bin"),
                     load(ASSETS, "font48.bin"), load(ASSETS, "icons.bin")};
    board_ui_init(&a, on_toggle);
    board_init(&b);
    board_ui_update(&b, LINK_SERVER, "http://192.168.1.10:3000");
    shot("waiting");

    char *json = (char *)load(FIXTURES, "snapshot.json");
    assert(board_handle(&b, json, strlen(json), now_ms) == BOARD_CHANGED);
    free(json);
    board_ui_update(&b, LINK_ONLINE, "");
    board_ui_set_clock(10, 0);
    shot("tasks");

    static uint8_t before[sizeof frame];
    memcpy(before, frame, sizeof frame);
    board_ui_update(&b, LINK_ONLINE, "");
    run(100);
    assert(same_as(before));

    // 横滑翻页，且不会误触任务；到头不再翻
    drag(400, 120, 100, 125);
    shot("weather");
    assert(toggles == 0 && !same_as(before));
    drag(400, 150, 100, 150);
    shot("calendar");
    drag(400, 150, 100, 150);
    drag(100, 150, 400, 150);
    drag(100, 150, 400, 150);
    run(100);
    assert(same_as(before) && toggles == 0);

    // 竖滑滚动，不误触
    drag(200, 240, 200, 120);
    assert(toggles == 0 && !same_as(before));
    drag(200, 120, 200, 270);
    run(1000);
    assert(same_as(before));

    // 点标签翻页
    drag(400, 300, 400, 300);
    drag(80, 300, 80, 300);
    assert(same_as(before));

    // 点第一条标记完成，位置不变；等确认时再点不会重复改
    int32_t first = b.tasks[0].id;
    drag(200, 60, 200, 60);
    assert(toggles == 1 && toggled == first && b.tasks[0].status == ST_DONE);
    shot("tasks-done");

    // 离线时不允许改
    board_ui_update(&b, LINK_SERVER, "x");
    drag(200, 130, 200, 130);
    assert(toggles == 1);
    shot("offline");
    run(3000);

    // 任务数量从多到无
    char msg[64];
    while (b.task_count) {
        snprintf(msg, sizeof msg, "{\"t\":\"task.delete\",\"rev\":%d,\"id\":%d}", (int)b.rev + 1, (int)b.tasks[0].id);
        assert(board_handle(&b, msg, strlen(msg), now_ms) == BOARD_CHANGED);
        board_ui_update(&b, LINK_ONLINE, "");
    }
    shot("empty");

    board_ui_show_setup("FamilyBoard-3F2A", "k7m2x9pq", "http://192.168.4.1");
    shot("setup");
    board_ui_show_target(40, 40, "用笔尖点红色十字的中心（1/3）");
    shot("calibrate");
    board_ui_show_board();
    shot("empty-again");
    puts("board_ui: 全部通过");
}
