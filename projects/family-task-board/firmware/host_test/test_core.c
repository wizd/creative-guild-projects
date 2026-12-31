// board_core 的单元测试。fixtures 由真实后端代码生成，见 make_fixtures.ts
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "board.h"
#include "touch_calib.h"

static board_t b;
static char out[128];

static char *read_file(const char *name)
{
    char path[512];
    snprintf(path, sizeof path, "%s/%s", FIXTURES, name);
    FILE *f = fopen(path, "rb");
    assert(f);
    char *buf = calloc(1, 1 << 17);
    assert(fread(buf, 1, (1 << 17) - 1, f) > 0);
    fclose(f);
    return buf;
}

static board_result_t feed(const char *json) { return board_handle(&b, json, strlen(json), 1000); }

static void load(void)
{
    board_init(&b);
    char *s = read_file("snapshot.json");
    assert(feed(s) == BOARD_CHANGED);
    free(s);
}

static task_t *task(int id)
{
    for (int i = 0; i < b.task_count; i++) {
        if (b.tasks[i].id == id) return &b.tasks[i];
    }
    return NULL;
}

#define UPSERT(rev, id, title, status)                                                      \
    "{\"t\":\"task.upsert\",\"rev\":" #rev ",\"task\":{\"id\":" #id ",\"title\":\"" title  \
    "\",\"status\":\"" status "\",\"priority\":\"normal\",\"assigneeId\":null,\"dueDate\":null}}"

static void test_snapshot(void)
{
    load();
    assert(b.synced && b.rev == 9 && b.member_count == 3 && b.task_count == 6);
    assert(strcmp(b.tasks[0].title, "还图书馆的书") == 0);
    assert(strcmp(b.tasks[1].title, "买牛奶和鸡蛋") == 0 && b.tasks[1].priority == PRI_HIGH);
    assert(b.tasks[5].status == ST_DONE);
    assert(strcmp(board_member(&b, b.tasks[1].assignee)->nickname, "爸爸") == 0);
    assert(board_member(&b, 1)->color == 0x2f6f9f);
    assert(b.weather.state == WEATHER_OK && b.weather.temp == 6 && b.weather.day_count == 5);
    assert(strcmp(b.calendar.today, "2026-12-31") == 0 && b.calendar.day_count == 31);
    assert(strcmp(b.calendar.lunar_date, "冬月廿三") == 0);
    assert(b.calendar.days[21].festival && strcmp(b.calendar.days[21].label, "冬至") == 0);
    int h, m;
    assert(board_clock(&b, 1000 + 61000, &h, &m) && h == 10 && m == 1);
}

static void test_order_matches_server(void)
{
    // 快照里的顺序就是服务器的顺序：打乱后再排，应当还原
    load();
    int ids[BOARD_MAX_TASKS];
    for (int i = 0; i < b.task_count; i++) ids[i] = b.tasks[i].id;
    char *s = read_file("snapshot.json");
    const char *p = strstr(s, "\"tasks\"");
    for (int i = 0; i < b.task_count; i++) {
        p = strstr(p, "\"id\":") + 5;
        assert(atoi(p) == ids[i]);
    }
    free(s);
    task_t tmp = b.tasks[0];
    b.tasks[0] = b.tasks[4];
    b.tasks[4] = tmp;
    board_sort(&b);
    for (int i = 0; i < b.task_count; i++) assert(b.tasks[i].id == ids[i]);
}

static void test_increments(void)
{
    load();
    assert(feed(UPSERT(10, 50, "新任务", "todo")) == BOARD_CHANGED && b.task_count == 7 && b.rev == 10);
    assert(feed(UPSERT(10, 50, "重复的", "todo")) == BOARD_UNCHANGED);
    assert(feed(UPSERT(12, 50, "跳号", "todo")) == BOARD_NEED_SYNC && b.rev == 10);
    assert(strcmp(task(50)->title, "新任务") == 0);
    assert(feed("{\"t\":\"task.delete\",\"rev\":11,\"id\":50}") == BOARD_CHANGED && !task(50) && b.task_count == 6);
    assert(feed("{\"t\":\"task.delete\",\"rev\":12,\"id\":777}") == BOARD_CHANGED && b.rev == 12);
    assert(feed("{\"t\":\"member.delete\",\"rev\":13,\"id\":1}") == BOARD_CHANGED);
    assert(b.member_count == 2 && !board_member(&b, 1));
    for (int i = 0; i < b.task_count; i++) assert(b.tasks[i].assignee != 1);
    assert(feed("{\"t\":\"member.upsert\",\"rev\":14,\"member\":{\"id\":2,\"nickname\":\"老妈\",\"avatar\":\"x\",\"color\":\"#010203\"}}") ==
           BOARD_CHANGED);
    assert(strcmp(board_member(&b, 2)->nickname, "老妈") == 0 && board_member(&b, 2)->color == 0x010203);
    assert(feed("{\"t\":\"weather\",\"weather\":{\"state\":\"error\",\"message\":\"连不上天气服务\"}}") == BOARD_CHANGED);
    assert(b.weather.state == WEATHER_ERROR && b.rev == 14);
    assert(feed("{\"t\":\"calendar\"}") == BOARD_NEED_SYNC);
    assert(feed("{\"t\":\"future.thing\"}") == BOARD_UNCHANGED);
}

static void test_toggle(void)
{
    load();
    int id = b.tasks[0].id;
    assert(board_toggle(&b, id, 1000, out, sizeof out));
    char want[128];
    snprintf(want, sizeof want, "{\"t\":\"task.setStatus\",\"ref\":1,\"id\":%d,\"status\":\"done\"}", id);
    assert(strcmp(out, want) == 0);
    assert(task(id)->status == ST_DONE && b.tasks[0].id == id);  // 不会立刻跳走
    assert(!board_toggle(&b, id, 1000, out, sizeof out));        // 等确认期间不重复发

    // 失败：还原并提示
    assert(feed("{\"t\":\"ack\",\"ref\":1,\"ok\":false,\"error\":\"任务不存在\"}") == BOARD_CHANGED);
    assert(task(id)->status == ST_TODO && strcmp(b.notice, "任务不存在") == 0);

    // 成功
    assert(board_toggle(&b, id, 1000, out, sizeof out));
    assert(feed("{\"t\":\"ack\",\"ref\":2,\"ok\":true}") == BOARD_CHANGED && !task(id)->pending);
    assert(!board_expire(&b, 999999) && task(id)->status == ST_DONE);
    assert(!board_toggle(&b, 777, 1000, out, sizeof out));
}

static void test_toggle_race_and_timeout(void)
{
    load();
    assert(feed(UPSERT(10, 60, "甲", "todo")) == BOARD_CHANGED);
    // 自己的广播先于 ack 到达
    assert(board_toggle(&b, 60, 1000, out, sizeof out));
    assert(feed(UPSERT(11, 60, "甲", "done")) == BOARD_CHANGED && !task(60)->pending);

    // 还没确认时别人把它改成进行中：界面保持自己的，超时后以服务器为准
    assert(board_toggle(&b, 60, 0xFFFFFF00u, out, sizeof out));  // 毫秒计数即将回绕
    assert(feed(UPSERT(12, 60, "乙", "doing")) == BOARD_CHANGED);
    assert(task(60)->pending && task(60)->status == ST_TODO && strcmp(task(60)->title, "乙") == 0);
    assert(!board_expire(&b, 0xFFFFFF00u + 4999));
    assert(board_expire(&b, 0xFFFFFF00u + 5000));
    assert(task(60)->status == ST_DOING && b.notice[0]);
}

static void test_full(void)
{
    load();
    char msg[300];
    int rev = b.rev;
    while (b.task_count < BOARD_MAX_TASKS) {
        rev++;
        snprintf(msg, sizeof msg,
                 "{\"t\":\"task.upsert\",\"rev\":%d,\"task\":{\"id\":%d,\"title\":\"x\",\"status\":\"todo\",\"priority\":\"low\","
                 "\"assigneeId\":null,\"dueDate\":null}}", rev, 1000 + rev);
        assert(feed(msg) == BOARD_CHANGED);
    }
    snprintf(msg, sizeof msg,
             "{\"t\":\"task.upsert\",\"rev\":%d,\"task\":{\"id\":9999,\"title\":\"x\",\"status\":\"todo\",\"priority\":\"low\","
             "\"assigneeId\":null,\"dueDate\":null}}", rev + 1);
    assert(feed(msg) == BOARD_NEED_SYNC && b.task_count == BOARD_MAX_TASKS);
}

static void test_bad_input(void)
{
    load();
    board_t *before = malloc(sizeof b);
    *before = b;
    static const char *const BAD[] = {
        "", "[]", "null", "{\"t\":5}", "{\"t\":\"snapshot\"}", "{\"t\":\"snapshot\",\"v\":2}",
        "{\"t\":\"snapshot\",\"v\":1,\"rev\":1,\"now\":1,\"tz\":0,\"calendar\":{},\"weather\":{}}",
        "{\"t\":\"task.upsert\",\"rev\":10}", "{\"t\":\"task.upsert\",\"rev\":10,\"task\":{\"id\":-1}}",
        "{\"t\":\"task.upsert\",\"rev\":1e99,\"task\":{}}", "{\"t\":\"task.delete\",\"rev\":10,\"id\":\"x\"}",
        "{\"t\":\"member.upsert\",\"rev\":10,\"member\":7}", "{\"t\":\"weather\",\"weather\":[]}", "{\"t\":\"ack\"}",
    };
    for (size_t i = 0; i < sizeof BAD / sizeof *BAD; i++) assert(feed(BAD[i]) == BOARD_BAD_MESSAGE);
    assert(memcmp(before, &b, sizeof b) == 0);
    free(before);

    // 截断与逐字节破坏都不能崩溃（由 ASan/UBSan 把关）
    char *s = read_file("snapshot.json");
    size_t len = strlen(s);
    for (size_t n = 0; n < len; n += 7) {
        char *cut = malloc(n + 1);  // 紧贴边界，越界读会被发现
        memcpy(cut, s, n);
        board_handle(&b, cut, n, 0);
        free(cut);
    }
    srand(1);
    for (int i = 0; i < 3000; i++) {
        size_t at = rand() % len;
        char old = s[at];
        s[at] = rand();
        board_handle(&b, s, len, 0);
        s[at] = old;
    }
    free(s);
}

static void test_text(void)
{
    char t[32];
    board_copy_text(t, sizeof t, "🎂 买蛋糕❤️");
    assert(strcmp(t, "买蛋糕") == 0);
    char small[8];
    board_copy_text(small, sizeof small, "一二三");  // 9 字节放不下，保留完整的两个字
    assert(strcmp(small, "一二") == 0);
    board_copy_text(t, sizeof t, "a\xff\xe4\xb8");  // 非法与残缺序列
    assert(strcmp(t, "a") == 0);

    assert(board_due_text("2026-12-31", "2026-12-31", t, sizeof t) == DUE_TODAY && !strcmp(t, "今天"));
    assert(board_due_text("2027-01-01", "2026-12-31", t, sizeof t) == DUE_LATER && !strcmp(t, "明天"));
    assert(board_due_text("2028-02-29", "2028-03-01", t, sizeof t) == DUE_LATE && !strcmp(t, "昨天到期"));
    assert(board_due_text("2026-12-08", "2026-12-31", t, sizeof t) == DUE_LATE && !strcmp(t, "12月8日到期"));
    assert(board_due_text("2027-01-05", "2026-12-31", t, sizeof t) == DUE_LATER && !strcmp(t, "2027年1月5日"));
    assert(board_due_text("", "2026-12-31", t, sizeof t) == DUE_NONE && !t[0]);

    char url[64];
    assert(board_ws_url("http://192.168.1.10:3000", url, sizeof url) && !strcmp(url, "ws://192.168.1.10:3000/ws?client=device"));
    assert(board_ws_url("https://board.example.com/", url, sizeof url) && !strcmp(url, "wss://board.example.com/ws?client=device"));
    assert(!board_ws_url("192.168.1.10", url, sizeof url));
    assert(!board_ws_url("http://", url, sizeof url));
    assert(!board_ws_url("http://a/b", url, sizeof url));
    assert(!board_ws_url("http://aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", url, sizeof url));
}

static void test_form(void)
{
    char v[16];
    const char *body = "xssid=no&ssid=My%20Home+5G&pass=a%26b%3D%25&empty=&cn=%E5%AE%B6";
    assert(board_form_field(body, "ssid", v, sizeof v) && !strcmp(v, "My Home 5G"));
    assert(board_form_field(body, "pass", v, sizeof v) && !strcmp(v, "a&b=%"));
    assert(board_form_field(body, "empty", v, sizeof v) && !v[0]);
    assert(board_form_field(body, "cn", v, sizeof v) && !strcmp(v, "家"));
    assert(!board_form_field(body, "nope", v, sizeof v));
    assert(!board_form_field("t=a%0D%0AX-Evil:1", "t", v, sizeof v));
    assert(!board_form_field("t=0123456789abcdef", "t", v, sizeof v));  // 差一个字节放不下
    assert(!board_form_field("t=%4", "t", v, sizeof v) && !board_form_field("t=%", "t", v, sizeof v));
}

static void test_calibration(void)
{
    const touch_point_t screen[3] = {{40, 40}, {440, 160}, {240, 280}};
    // 模拟轴互换并反向的面板
    touch_point_t raw[3];
    for (int i = 0; i < 3; i++) raw[i] = (touch_point_t){3800 - screen[i].y * 11, 300 + screen[i].x * 7};
    touch_matrix_t m;
    assert(touch_calibrate(raw, screen, &m));
    for (int x = 0; x < 480; x += 37) {
        for (int y = 0; y < 320; y += 23) {
            touch_point_t p = touch_map(&m, (touch_point_t){3800 - y * 11, 300 + x * 7}, 480, 320);
            assert(abs(p.x - x) <= 1 && abs(p.y - y) <= 1);
        }
    }
    touch_point_t edge = touch_map(&m, (touch_point_t){4095, 0}, 480, 320);
    assert(edge.x == 0 && edge.y == 0);
    const touch_point_t same[3] = {{2000, 2000}, {2005, 2001}, {1999, 1998}};
    assert(!touch_calibrate(same, screen, &m));
}

int main(void)
{
    test_snapshot();
    test_order_matches_server();
    test_increments();
    test_toggle();
    test_toggle_race_and_timeout();
    test_full();
    test_bad_input();
    test_text();
    test_form();
    test_calibration();
    puts("board_core: 10 组测试全部通过");
}
