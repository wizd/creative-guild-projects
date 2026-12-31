// 其他任务发给 UI 任务的事件
#pragma once
#include <stdbool.h>
#include <stddef.h>

typedef enum {
    EV_NET_UP,
    EV_NET_DOWN,
    EV_WS_UP,
    EV_WS_DOWN,
    EV_WS_REFUSED,       // 服务器拒绝了令牌
    EV_WS_MESSAGE,       // data 由接收者 free
    EV_SETUP_ACTIVITY,   // 有人在用设置页，别睡
    EV_SETUP_SAVED,
} event_type_t;

typedef struct {
    event_type_t type;
    char *data;
    size_t len;
} event_t;

void events_init(void);
void events_post(event_type_t type);
/** 队列满时丢弃并返回 false，data 仍归调用者 */
bool events_post_data(event_type_t type, char *data, size_t len);
/** 等待至多 wait_ms，取到事件返回 true */
bool events_receive(event_t *out, unsigned wait_ms);
