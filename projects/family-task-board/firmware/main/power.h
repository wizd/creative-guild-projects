#pragma once
#include <stdbool.h>
#include <stdint.h>

void power_init(void);
/** 每轮主循环调用；BOOT 键连续按住 3 秒时返回一次 true */
bool power_button_held(uint32_t now_ms);
/** 进入深睡，触摸屏幕或按 BOOT 键唤醒（等于重新启动）。不返回 */
void power_sleep(void) __attribute__((noreturn));
