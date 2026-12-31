// 与硬件打交道的部分。真机实现在 display.c / touch.c / wifi.c，QEMU 实现在 platform_qemu.c
#pragma once
#include <stdbool.h>

#include "settings.h"
#include "touch_calib.h"

/** 初始化屏幕、触摸和 LVGL 的显示与输入设备，点亮背光 */
void platform_display_init(void);
/** 关背光并让屏幕进入睡眠，之后只能深睡或重启 */
void platform_display_sleep(void);

/** 触摸是否需要校准（QEMU 不需要） */
bool platform_touch_needs_calibration(void);
/** 读原始坐标，没按下返回 false */
bool platform_touch_raw(touch_point_t *out);
void platform_touch_set_matrix(const touch_matrix_t *m);

/** 连上 WiFi 并保持重连；状态变化通过 EV_NET_UP / EV_NET_DOWN 上报 */
void platform_net_start(const settings_t *s);
/** 开热点供配网。ssid、password 由这里填写，url 是设置页地址 */
void platform_net_start_setup(char ssid[33], char password[65], char url[64]);
void platform_net_stop(void);
