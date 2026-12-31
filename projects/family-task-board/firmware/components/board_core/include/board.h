// 看板模型与协议 v1（契约见仓库根目录 SPEC.md 第 5 节）。
// 纯 C，无锁：只能由一个任务使用。
#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define BOARD_MAX_TASKS 64  // 快照最多 40 条，余量给之后的增量
#define BOARD_MAX_MEMBERS 16
#define BOARD_ACK_TIMEOUT_MS 5000

typedef enum { ST_TODO, ST_DOING, ST_DONE } task_status_t;
typedef enum { PRI_LOW, PRI_NORMAL, PRI_HIGH } task_priority_t;
typedef enum { WX_CLEAR, WX_PARTLY, WX_CLOUDY, WX_RAIN, WX_THUNDER, WX_SNOW, WX_FOG, WX_COUNT } wx_icon_t;
typedef enum { WEATHER_NONE, WEATHER_UNCONFIGURED, WEATHER_ERROR, WEATHER_OK } weather_state_t;

typedef struct {
    int32_t id;
    char title[241];  // 服务器限 80 个 UTF-16 单元，UTF-8 最多 240 字节
    task_status_t status;
    task_priority_t priority;
    int32_t assignee;  // 0 表示没有
    char due[11];      // YYYY-MM-DD 或空串
    // 本地已改、还没收到确认的状态
    bool pending;
    task_status_t confirmed;
    int32_t ref;
    uint32_t deadline_ms;
} task_t;

typedef struct {
    int32_t id;
    char nickname[40];
    uint32_t color;
} member_t;

typedef struct {
    uint8_t weekday;  // 周一为 0
    int8_t min, max;
    uint8_t pop;
    wx_icon_t icon;
} weather_day_t;

typedef struct {
    weather_state_t state;
    bool stale;
    char city[40];
    char description[40];
    char message[100];
    int8_t temp, feels_like;
    uint8_t humidity;
    float wind;
    wx_icon_t icon;
    weather_day_t days[5];
    uint8_t day_count;
} weather_t;

typedef struct {
    char label[16];
    bool festival;
    char holiday;  // 'o' 放假，'w' 补班，0 无
} cal_day_t;

typedef struct {
    char today[11];
    uint8_t weekday;
    char lunar_year[24];
    char lunar_date[24];
    char labels[64];  // 空格分隔
    uint16_t year;
    uint8_t month, first_weekday, day_count;
    cal_day_t days[31];
} calendar_t;

typedef struct {
    bool synced;  // 收到过快照
    int32_t rev;
    int32_t next_ref;
    task_t tasks[BOARD_MAX_TASKS];
    int task_count;
    member_t members[BOARD_MAX_MEMBERS];
    int member_count;
    weather_t weather;
    calendar_t calendar;
    int64_t server_now;  // 最近一次服务器时间（UTC 秒）
    int32_t tz_minutes;
    uint32_t server_now_at_ms;
    char notice[100];  // 要提示给用户的一句话，取走后清空
} board_t;

typedef enum {
    BOARD_UNCHANGED,
    BOARD_CHANGED,
    BOARD_NEED_SYNC,  // 漏了事件或装不下，应发送 {"t":"sync"}
    BOARD_BAD_MESSAGE,
} board_result_t;

void board_init(board_t *b);
/** 处理一条完整的服务器消息。失败时模型不变。 */
board_result_t board_handle(board_t *b, const char *json, size_t len, uint32_t now_ms);
/** 完成/取消完成。先改本地，把要发送的消息写进 out；任务不存在或仍在等确认时返回 false。 */
bool board_toggle(board_t *b, int32_t id, uint32_t now_ms, char *out, size_t out_size);
/** 还原超时未确认的修改，有还原则返回 true。 */
bool board_expire(board_t *b, uint32_t now_ms);
/** 与服务器相同的顺序。toggle 和增量更新不自动排序，免得手指下的行跳走。 */
void board_sort(board_t *b);
const member_t *board_member(const board_t *b, int32_t id);

/** 看板时区的当前时间，没同步过返回 false */
bool board_clock(const board_t *b, uint32_t now_ms, int *hour, int *minute);

typedef enum { DUE_NONE, DUE_LATE, DUE_TODAY, DUE_LATER } due_tone_t;
/** 写出“今天”“昨天到期”“1月5日”这样的短文字 */
due_tone_t board_due_text(const char *due, const char *today, char *out, size_t size);
extern const char *const BOARD_WEEKDAYS[7];

/** 复制 UTF-8，去掉屏幕字库没有的表情符号，不会截断半个字符 */
void board_copy_text(char *dst, size_t size, const char *src);
/** http://host:3000 → ws://host:3000/ws?client=device；格式不对返回 false */
bool board_ws_url(const char *server, char *out, size_t size);
/** 从 application/x-www-form-urlencoded 里取一个字段；缺失、过长或含控制字符返回 false */
bool board_form_field(const char *body, const char *name, char *out, size_t size);
