// 到看板服务器的 WebSocket。断线自动重连，收到的消息投进事件队列
#pragma once
#include <stdbool.h>

#include "settings.h"

void link_start(const settings_t *s);
/** 只能在 UI 任务调用；没连上或超时返回 false */
bool link_send(const char *json);
void link_stop(void);
