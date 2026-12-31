#include "board_ui.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "flash_font.h"

// 与网页同一套配色
#define C_BG lv_color_hex(0xeef2ef)
#define C_SURFACE lv_color_hex(0xffffff)
#define C_SUNKEN lv_color_hex(0xdfe7e2)
#define C_INK lv_color_hex(0x17211f)
#define C_SOFT lv_color_hex(0x54635e)
#define C_ACCENT lv_color_hex(0x186a5a)
#define C_RED lv_color_hex(0xb3361f)
#define C_AMBER lv_color_hex(0x8a5a00)

#define HEADER_H 38
#define TABS_H 40
#define CONTENT_H (UI_HEIGHT - HEADER_H - TABS_H)
#define ROW_H 52

enum { PAGE_TASKS, PAGE_WEATHER, PAGE_CALENDAR, PAGE_COUNT };
static const char *const PAGE_NAMES[] = {"任务", "天气", "日历"};

static lv_font_t f12, f16, f20, f48;
static lv_image_dsc_t big_icons[WX_COUNT], small_icons[WX_COUNT], check_icon;
static void (*toggle_cb)(int32_t);

static lv_obj_t *header_date, *header_link, *header_clock;
static lv_obj_t *pages[PAGE_COUNT], *tabs[PAGE_COUNT], *tab_labels[PAGE_COUNT];
static lv_obj_t *waiting, *waiting_title, *waiting_detail;
static lv_obj_t *overlay, *toast;
static lv_timer_t *toast_timer;
static int page;
static bool online;

typedef struct {
    lv_obj_t *root, *ring, *check, *title, *doing, *important, *due, *avatar, *initial;
    int32_t id;
} row_t;
static row_t rows[BOARD_MAX_TASKS];
static lv_obj_t *list, *list_empty;

static struct {
    lv_obj_t *body, *none, *icon, *temp, *city, *detail, *stale;
    struct {
        lv_obj_t *root, *name, *icon, *range, *pop;
    } day[5];
} wx;

static struct {
    lv_obj_t *day, *weekday, *lunar_year, *lunar_date, *labels, *title;
    struct {
        lv_obj_t *root, *number, *text, *mark;
    } cell[42];
    calendar_t shown;
} cal;

// ---------- 小工具 ----------

static lv_obj_t *box(lv_obj_t *parent, int32_t x, int32_t y, int32_t w, int32_t h)
{
    lv_obj_t *o = lv_obj_create(parent);
    lv_obj_remove_style_all(o);
    lv_obj_set_pos(o, x, y);
    lv_obj_set_size(o, w, h);
    lv_obj_set_scrollable(o, false);
    lv_obj_set_clickable(o, false);
    return o;
}

static lv_obj_t *label(lv_obj_t *parent, const lv_font_t *font, lv_color_t color, const char *text)
{
    lv_obj_t *o = lv_label_create(parent);
    lv_obj_set_style_text_font(o, font, 0);
    lv_obj_set_style_text_color(o, color, 0);
    lv_label_set_text(o, text);
    return o;
}

static lv_obj_t *label_at(lv_obj_t *parent, const lv_font_t *font, lv_color_t color, int32_t x, int32_t y, int32_t w,
                          lv_text_align_t align)
{
    lv_obj_t *o = label(parent, font, color, "");
    lv_label_set_long_mode(o, LV_LABEL_LONG_MODE_DOTS);
    lv_obj_set_pos(o, x, y);
    lv_obj_set_size(o, w, lv_font_get_line_height(font));
    lv_obj_set_style_text_align(o, align, 0);
    return o;
}

static void fill(lv_obj_t *o, lv_color_t color)
{
    lv_obj_set_style_bg_color(o, color, 0);
    lv_obj_set_style_bg_opa(o, LV_OPA_COVER, 0);
}

/** 内容没变就不碰，免得整块重绘（SPI 屏刷一整屏要约 0.1 秒） */
static void set_text(lv_obj_t *o, const char *text)
{
    if (strcmp(lv_label_get_text(o), text) != 0) lv_label_set_text(o, text);
}

static void set_color(lv_obj_t *o, lv_color_t color)
{
    if (!lv_color_eq(lv_obj_get_style_text_color(o, 0), color)) lv_obj_set_style_text_color(o, color, 0);
}

static void set_visible(lv_obj_t *o, bool visible)
{
    if (lv_obj_is_hidden(o) == visible) lv_obj_set_hidden(o, !visible);
}

static lv_obj_t *icon(lv_obj_t *parent, const lv_image_dsc_t *src, lv_color_t color)
{
    lv_obj_t *o = lv_image_create(parent);
    lv_image_set_src(o, src);
    lv_obj_set_style_image_recolor(o, color, 0);
    lv_obj_set_style_image_recolor_opa(o, LV_OPA_COVER, 0);
    return o;
}

static const uint8_t *load_icon(lv_image_dsc_t *dsc, const uint8_t *data, uint32_t size)
{
    *dsc = (lv_image_dsc_t){
        .header = {.magic = LV_IMAGE_HEADER_MAGIC, .cf = LV_COLOR_FORMAT_A8, .w = size, .h = size, .stride = size},
        .data_size = size * size,
        .data = data,
    };
    return data + size * size;
}

// ---------- 翻页 ----------

static void show_page(int next)
{
    page = next;
    for (int i = 0; i < PAGE_COUNT; i++) {
        set_visible(pages[i], i == page && lv_obj_is_hidden(waiting));
        fill(tabs[i], i == page ? C_ACCENT : C_SUNKEN);
        set_color(tab_labels[i], i == page ? C_SURFACE : C_INK);
    }
}

static void on_tab(lv_event_t *e) { show_page((int)(intptr_t)lv_event_get_user_data(e)); }

static void on_gesture(lv_event_t *e)
{
    LV_UNUSED(e);
    lv_dir_t dir = lv_indev_get_gesture_dir(lv_indev_active());
    if (dir != LV_DIR_LEFT && dir != LV_DIR_RIGHT) return;
    // 否则抬手时会被当成点了一条任务
    lv_indev_wait_release(lv_indev_active());
    int next = page + (dir == LV_DIR_LEFT ? 1 : -1);
    if (next >= 0 && next < PAGE_COUNT) show_page(next);
}

// ---------- 任务 ----------

static void on_row(lv_event_t *e)
{
    const row_t *row = lv_event_get_user_data(e);
    if (online) toggle_cb(row->id);
    else board_ui_toast("离线，暂时不能修改");
}

static void make_row(row_t *r)
{
    r->root = box(list, 0, 0, UI_WIDTH - 16, ROW_H);
    fill(r->root, C_SURFACE);
    lv_obj_set_style_radius(r->root, 8, 0);
    lv_obj_set_style_pad_hor(r->root, 12, 0);
    lv_obj_set_style_pad_column(r->root, 10, 0);
    lv_obj_set_style_bg_color(r->root, C_SUNKEN, LV_STATE_PRESSED);
    lv_obj_set_flex_flow(r->root, LV_FLEX_FLOW_ROW);
    lv_obj_set_flex_align(r->root, LV_FLEX_ALIGN_START, LV_FLEX_ALIGN_CENTER, LV_FLEX_ALIGN_CENTER);
    lv_obj_set_clickable(r->root, true);
    lv_obj_add_event_cb(r->root, on_row, LV_EVENT_CLICKED, r);

    r->ring = box(r->root, 0, 0, 26, 26);
    lv_obj_set_style_radius(r->ring, LV_RADIUS_CIRCLE, 0);
    lv_obj_set_style_border_width(r->ring, 2, 0);
    r->check = icon(r->ring, &check_icon, C_SURFACE);
    lv_obj_center(r->check);

    r->title = label(r->root, &f20, C_INK, "");
    lv_label_set_long_mode(r->title, LV_LABEL_LONG_MODE_DOTS);
    lv_obj_set_height(r->title, lv_font_get_line_height(&f20));
    lv_obj_set_flex_grow(r->title, 1);

    r->doing = label(r->root, &f16, C_ACCENT, "进行中");
    r->important = label(r->root, &f16, C_RED, "重要");
    r->due = label(r->root, &f16, C_SOFT, "");
    r->avatar = box(r->root, 0, 0, 30, 30);
    lv_obj_set_style_radius(r->avatar, LV_RADIUS_CIRCLE, 0);
    r->initial = label(r->avatar, &f16, C_SURFACE, "");
    lv_obj_center(r->initial);
}

static void first_char(char out[5], const char *text)
{
    int n = 1;
    while (n < 4 && (text[n] & 0xC0) == 0x80) n++;
    memcpy(out, text, n);
    out[n] = 0;
}

static void update_row(row_t *r, const task_t *t, const board_t *b)
{
    bool done = t->status == ST_DONE;
    r->id = t->id;
    set_text(r->title, t->title);
    set_color(r->title, done ? C_SOFT : C_INK);
    lv_text_decor_t decor = done ? LV_TEXT_DECOR_STRIKETHROUGH : LV_TEXT_DECOR_NONE;
    if (lv_obj_get_style_text_decor(r->title, 0) != decor) lv_obj_set_style_text_decor(r->title, decor, 0);

    lv_color_t ring = done ? C_ACCENT : t->priority == PRI_HIGH ? C_RED : C_SOFT;
    if (!lv_color_eq(lv_obj_get_style_border_color(r->ring, 0), ring)) lv_obj_set_style_border_color(r->ring, ring, 0);
    lv_opa_t ring_fill = done ? LV_OPA_COVER : LV_OPA_TRANSP;
    if (lv_obj_get_style_bg_opa(r->ring, 0) != ring_fill) {
        lv_obj_set_style_bg_color(r->ring, C_ACCENT, 0);
        lv_obj_set_style_bg_opa(r->ring, ring_fill, 0);
    }
    set_visible(r->check, done);
    set_visible(r->doing, t->status == ST_DOING);
    set_visible(r->important, !done && t->priority == PRI_HIGH);

    char due[32];
    due_tone_t tone = board_due_text(t->due, b->calendar.today, due, sizeof due);
    set_text(r->due, due);
    set_color(r->due, tone == DUE_LATE ? C_RED : tone == DUE_TODAY ? C_AMBER : C_SOFT);
    set_visible(r->due, !done && tone != DUE_NONE);

    const member_t *m = board_member(b, t->assignee);
    set_visible(r->avatar, m != NULL);
    if (m) {
        char initial[5];
        first_char(initial, m->nickname);
        set_text(r->initial, initial);
        lv_color_t color = lv_color_hex(m->color);
        if (!lv_color_eq(lv_obj_get_style_bg_color(r->avatar, 0), color) ||
            lv_obj_get_style_bg_opa(r->avatar, 0) != LV_OPA_COVER) {
            fill(r->avatar, color);
        }
    }
    set_visible(r->root, true);
}

static void update_tasks(const board_t *b)
{
    for (int i = 0; i < BOARD_MAX_TASKS; i++) {
        if (i < b->task_count) {
            if (!rows[i].root) make_row(&rows[i]);
            update_row(&rows[i], &b->tasks[i], b);
        } else if (rows[i].root) {
            set_visible(rows[i].root, false);
        }
    }
    set_visible(list_empty, b->task_count == 0);
}

static void make_tasks(lv_obj_t *p)
{
    list = box(p, 0, 0, UI_WIDTH, CONTENT_H);
    lv_obj_set_style_pad_hor(list, 8, 0);
    lv_obj_set_style_pad_bottom(list, 8, 0);
    lv_obj_set_style_pad_row(list, 6, 0);
    lv_obj_set_flex_flow(list, LV_FLEX_FLOW_COLUMN);
    lv_obj_set_scrollable(list, true);
    lv_obj_set_clickable(list, true);
    lv_obj_set_scroll_dir(list, LV_DIR_VER);
    list_empty = label(p, &f20, C_SOFT, "没有要做的事");
    lv_obj_center(list_empty);
}

// ---------- 天气 ----------

static void make_weather(lv_obj_t *p)
{
    wx.none = label(p, &f20, C_SOFT, "");
    lv_obj_set_width(wx.none, UI_WIDTH - 60);
    lv_obj_set_style_text_align(wx.none, LV_TEXT_ALIGN_CENTER, 0);
    lv_obj_center(wx.none);

    wx.body = box(p, 0, 0, UI_WIDTH, CONTENT_H);
    wx.icon = icon(wx.body, &big_icons[0], C_INK);
    lv_obj_set_pos(wx.icon, 24, 14);
    wx.temp = label_at(wx.body, &f48, C_INK, 104, 14, 120, LV_TEXT_ALIGN_LEFT);
    wx.city = label_at(wx.body, &f20, C_INK, 232, 14, 236, LV_TEXT_ALIGN_LEFT);
    wx.detail = label_at(wx.body, &f16, C_SOFT, 232, 42, 236, LV_TEXT_ALIGN_LEFT);
    wx.stale = label_at(wx.body, &f16, C_AMBER, 232, 64, 236, LV_TEXT_ALIGN_LEFT);
    lv_label_set_text(wx.stale, "数据较旧，正在重试");

    for (int i = 0; i < 5; i++) {
        lv_obj_t *d = box(wx.body, 8 + i * 94, 98, 88, CONTENT_H - 98 - 8);
        fill(d, C_SURFACE);
        lv_obj_set_style_radius(d, 8, 0);
        wx.day[i].root = d;
        wx.day[i].name = label_at(d, &f16, C_INK, 0, 8, 88, LV_TEXT_ALIGN_CENTER);
        wx.day[i].icon = icon(d, &small_icons[0], C_INK);
        lv_obj_set_pos(wx.day[i].icon, 28, 33);
        wx.day[i].range = label_at(d, &f16, C_INK, 0, 74, 88, LV_TEXT_ALIGN_CENTER);
        wx.day[i].pop = label_at(d, &f16, C_SOFT, 0, 100, 88, LV_TEXT_ALIGN_CENTER);
    }
}

static void update_weather(const weather_t *w)
{
    bool ok = w->state == WEATHER_OK;
    set_visible(wx.body, ok);
    set_visible(wx.none, !ok);
    if (!ok) {
        set_text(wx.none, w->state == WEATHER_UNCONFIGURED ? "服务器还没配置天气" : w->message);
        return;
    }
    char text[96];
    lv_image_set_src(wx.icon, &big_icons[w->icon]);
    snprintf(text, sizeof text, "%d°", w->temp);
    set_text(wx.temp, text);
    snprintf(text, sizeof text, "%s %s", w->city, w->description);
    set_text(wx.city, text);
    snprintf(text, sizeof text, "体感 %d°  湿度 %d%%  风 %d 米/秒", w->feels_like, w->humidity, (int)(w->wind + 0.5f));
    set_text(wx.detail, text);
    set_visible(wx.stale, w->stale);

    for (int i = 0; i < 5; i++) {
        set_visible(wx.day[i].root, i < w->day_count);
        if (i >= w->day_count) continue;
        const weather_day_t *d = &w->days[i];
        snprintf(text, sizeof text, "周%s", BOARD_WEEKDAYS[d->weekday]);
        set_text(wx.day[i].name, i == 0 ? "今天" : text);
        lv_image_set_src(wx.day[i].icon, &small_icons[d->icon]);
        snprintf(text, sizeof text, "%d°/%d°", d->min, d->max);
        set_text(wx.day[i].range, text);
        snprintf(text, sizeof text, "降水 %d%%", d->pop);
        set_text(wx.day[i].pop, d->pop >= 10 ? text : "");
    }
}

// ---------- 日历 ----------

#define CAL_X 130
#define CELL_W 49
#define CELL_H 36

static void make_calendar(lv_obj_t *p)
{
    cal.day = label_at(p, &f48, C_ACCENT, 0, 6, CAL_X, LV_TEXT_ALIGN_CENTER);
    cal.weekday = label_at(p, &f20, C_INK, 0, 72, CAL_X, LV_TEXT_ALIGN_CENTER);
    cal.lunar_date = label_at(p, &f20, C_INK, 0, 108, CAL_X, LV_TEXT_ALIGN_CENTER);
    cal.lunar_year = label_at(p, &f16, C_SOFT, 0, 136, CAL_X, LV_TEXT_ALIGN_CENTER);
    cal.labels = label_at(p, &f16, C_RED, 6, 166, CAL_X - 12, LV_TEXT_ALIGN_CENTER);
    lv_label_set_long_mode(cal.labels, LV_LABEL_LONG_MODE_WRAP);
    lv_obj_set_height(cal.labels, LV_SIZE_CONTENT);

    for (int i = 0; i < 7; i++) {
        lv_obj_t *l = label_at(p, &f12, C_SOFT, CAL_X + i * CELL_W, 2, CELL_W, LV_TEXT_ALIGN_CENTER);
        lv_label_set_text(l, BOARD_WEEKDAYS[i]);
    }
    for (int i = 0; i < 42; i++) {
        lv_obj_t *c = box(p, CAL_X + i % 7 * CELL_W, 20 + i / 7 * CELL_H, CELL_W, CELL_H);
        lv_obj_set_style_radius(c, 6, 0);
        cal.cell[i].root = c;
        cal.cell[i].number = label_at(c, &f16, C_INK, 0, 0, CELL_W, LV_TEXT_ALIGN_CENTER);
        cal.cell[i].text = label_at(c, &f12, C_SOFT, 0, 19, CELL_W, LV_TEXT_ALIGN_CENTER);
        cal.cell[i].mark = label(c, &f12, C_RED, "");
        lv_obj_align(cal.cell[i].mark, LV_ALIGN_TOP_RIGHT, -1, 0);
    }
}

static void update_calendar(const calendar_t *c)
{
    if (memcmp(c, &cal.shown, sizeof *c) == 0) return;
    cal.shown = *c;

    char text[48];
    int today = atoi(c->today + 8);
    lv_label_set_text_fmt(cal.day, "%d", today);
    lv_label_set_text_fmt(cal.weekday, "星期%s", BOARD_WEEKDAYS[c->weekday]);
    lv_label_set_text(cal.lunar_year, c->lunar_year);
    lv_label_set_text(cal.lunar_date, c->lunar_date);
    lv_label_set_text(cal.labels, c->labels);
    snprintf(text, sizeof text, "%d月%d日 星期%s", c->month, today, BOARD_WEEKDAYS[c->weekday]);
    lv_label_set_text(header_date, text);

    for (int i = 0; i < 42; i++) {
        int d = i - c->first_weekday;
        bool used = d >= 0 && d < c->day_count;
        set_visible(cal.cell[i].root, used);
        if (!used) continue;
        const cal_day_t *day = &c->days[d];
        bool is_today = d + 1 == today;
        fill(cal.cell[i].root, is_today ? C_ACCENT : C_BG);
        lv_label_set_text_fmt(cal.cell[i].number, "%d", d + 1);
        lv_label_set_text(cal.cell[i].text, day->label);
        lv_label_set_text(cal.cell[i].mark, day->holiday == 'o' ? "休" : day->holiday ? "班" : "");
        set_color(cal.cell[i].number, is_today ? C_SURFACE : C_INK);
        set_color(cal.cell[i].text, is_today ? C_SURFACE : day->festival ? C_RED : C_SOFT);
        set_color(cal.cell[i].mark, is_today ? C_SURFACE : day->holiday == 'o' ? C_RED : C_SOFT);
    }
}

// ---------- 对外接口 ----------

void board_ui_init(const ui_assets_t *a, void (*on_toggle)(int32_t))
{
    toggle_cb = on_toggle;
    flash_font_init(&f12, a->font12);
    flash_font_init(&f16, a->font16);
    flash_font_init(&f20, a->font20);
    flash_font_init(&f48, a->font48);
    const uint8_t *p = a->icons;
    for (int i = 0; i < WX_COUNT; i++) p = load_icon(&big_icons[i], p, 64);
    for (int i = 0; i < WX_COUNT; i++) p = load_icon(&small_icons[i], p, 32);
    load_icon(&check_icon, p, 18);

    lv_obj_t *screen = lv_screen_active();
    lv_obj_remove_style_all(screen);
    fill(screen, C_BG);
    lv_obj_set_scrollable(screen, false);
    lv_obj_add_event_cb(screen, on_gesture, LV_EVENT_GESTURE, NULL);

    header_date = label_at(screen, &f20, C_INK, 12, 6, 240, LV_TEXT_ALIGN_LEFT);
    header_link = label_at(screen, &f16, C_RED, 260, 9, 130, LV_TEXT_ALIGN_RIGHT);
    header_clock = label_at(screen, &f20, C_INK, 398, 6, 70, LV_TEXT_ALIGN_RIGHT);

    for (int i = 0; i < PAGE_COUNT; i++) {
        pages[i] = box(screen, 0, HEADER_H, UI_WIDTH, CONTENT_H);
        tabs[i] = box(screen, i * (UI_WIDTH / PAGE_COUNT), UI_HEIGHT - TABS_H, UI_WIDTH / PAGE_COUNT, TABS_H);
        lv_obj_set_clickable(tabs[i], true);
        lv_obj_add_event_cb(tabs[i], on_tab, LV_EVENT_CLICKED, (void *)(intptr_t)i);
        tab_labels[i] = label(tabs[i], &f20, C_INK, PAGE_NAMES[i]);
        lv_obj_center(tab_labels[i]);
    }
    make_tasks(pages[PAGE_TASKS]);
    make_weather(pages[PAGE_WEATHER]);
    make_calendar(pages[PAGE_CALENDAR]);

    waiting = box(screen, 0, HEADER_H, UI_WIDTH, CONTENT_H);
    waiting_title = label_at(waiting, &f20, C_INK, 20, 64, UI_WIDTH - 40, LV_TEXT_ALIGN_CENTER);
    waiting_detail = label_at(waiting, &f16, C_SOFT, 20, 98, UI_WIDTH - 40, LV_TEXT_ALIGN_CENTER);
    lv_obj_t *hint = label_at(waiting, &f16, C_SOFT, 20, 190, UI_WIDTH - 40, LV_TEXT_ALIGN_CENTER);
    lv_label_set_text(hint, "一直连不上？按住 BOOT 键 3 秒重新设置");

    toast = box(lv_layer_top(), 0, 0, LV_SIZE_CONTENT, LV_SIZE_CONTENT);
    fill(toast, C_INK);
    lv_obj_set_style_radius(toast, 8, 0);
    lv_obj_set_style_pad_hor(toast, 16, 0);
    lv_obj_set_style_pad_ver(toast, 10, 0);
    lv_obj_align(toast, LV_ALIGN_BOTTOM_MID, 0, -TABS_H - 10);
    label(toast, &f16, C_SURFACE, "");
    set_visible(toast, false);
    show_page(PAGE_TASKS);
}

void board_ui_update(const board_t *b, ui_link_t link, const char *target)
{
    static const char *const TITLES[] = {"正在连接 WiFi", "正在连接看板服务器", "服务器不认这块屏的令牌", "正在读取任务"};
    static const char *const SHORT[] = {"WiFi 断开", "服务器断开", "令牌无效", ""};
    online = link == LINK_ONLINE && b->synced;
    set_text(header_link, b->synced ? SHORT[link] : "");
    set_text(waiting_title, TITLES[link]);
    set_text(waiting_detail, target);
    if (lv_obj_is_hidden(waiting) != b->synced) {
        set_visible(waiting, !b->synced);
        show_page(page);
    }
    if (!b->synced) return;
    update_tasks(b);
    update_weather(&b->weather);
    update_calendar(&b->calendar);
}

void board_ui_set_clock(int hour, int minute)
{
    char text[8];
    snprintf(text, sizeof text, "%02u:%02u", (unsigned)hour % 100, (unsigned)minute % 100);
    set_text(header_clock, text);
}

static void hide_toast(lv_timer_t *t)
{
    LV_UNUSED(t);
    toast_timer = NULL;
    set_visible(toast, false);
}

void board_ui_toast(const char *text)
{
    lv_label_set_text(lv_obj_get_child(toast, 0), text);
    set_visible(toast, true);
    if (toast_timer) lv_timer_delete(toast_timer);
    toast_timer = lv_timer_create(hide_toast, 2500, NULL);
    lv_timer_set_repeat_count(toast_timer, 1);
}

static lv_obj_t *open_overlay(void)
{
    board_ui_show_board();
    overlay = box(lv_layer_top(), 0, 0, UI_WIDTH, UI_HEIGHT);
    fill(overlay, C_BG);
    lv_obj_set_clickable(overlay, true);  // 挡住下面的看板
    return overlay;
}

void board_ui_show_board(void)
{
    if (overlay) lv_obj_delete(overlay);
    overlay = NULL;
}

void board_ui_show_setup(const char *ssid, const char *password, const char *url)
{
    lv_obj_t *o = open_overlay();
    lv_obj_t *title = label_at(o, &f20, C_INK, 20, 16, 440, LV_TEXT_ALIGN_LEFT);
    lv_label_set_text(title, "设置这块屏");

    char text[160];
    lv_obj_t *qr = lv_qrcode_create(o);
    lv_qrcode_set_size(qr, 168);
    lv_qrcode_set_dark_color(qr, C_INK);
    lv_qrcode_set_light_color(qr, C_SURFACE);
    int n = snprintf(text, sizeof text, "WIFI:T:WPA;S:%s;P:%s;;", ssid, password);
    lv_qrcode_update(qr, text, n);
    lv_obj_set_pos(qr, 24, 68);
    lv_obj_set_style_border_width(qr, 8, 0);
    lv_obj_set_style_border_color(qr, C_SURFACE, 0);

    lv_obj_t *steps = label(o, &f16, C_INK, "");
    lv_label_set_text_fmt(steps, "1. 手机扫码，连上这个热点\n%s\n密码 %s", ssid, password);
    lv_obj_set_pos(steps, 232, 68);
    lv_obj_set_width(steps, 236);
    lv_obj_set_style_text_line_space(steps, 4, 0);
    lv_obj_t *second = label(o, &f16, C_INK, "");
    lv_label_set_text_fmt(second, "2. 用手机浏览器打开\n%s", url);
    lv_obj_set_pos(second, 232, 168);
    lv_obj_set_width(second, 236);
    lv_obj_set_style_text_line_space(second, 4, 0);
}

void board_ui_show_target(int32_t x, int32_t y, const char *text)
{
    lv_obj_t *o = open_overlay();
    fill(box(o, x - 14, y - 1, 29, 3), C_RED);
    fill(box(o, x - 1, y - 14, 3, 29), C_RED);
    lv_obj_t *l = label(o, &f20, C_INK, text);
    lv_obj_align(l, LV_ALIGN_CENTER, 0, y > UI_HEIGHT / 2 ? -50 : 50);
}

void board_ui_show_message(const char *title, const char *detail)
{
    lv_obj_t *o = open_overlay();
    lv_obj_t *t = label_at(o, &f20, C_INK, 20, 120, UI_WIDTH - 40, LV_TEXT_ALIGN_CENTER);
    lv_label_set_text(t, title);
    lv_obj_t *d = label_at(o, &f16, C_SOFT, 20, 156, UI_WIDTH - 40, LV_TEXT_ALIGN_CENTER);
    lv_label_set_text(d, detail);
}
