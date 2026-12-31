#pragma once
#include "driver/spi_master.h"

/** 把 XPT2046 挂到已初始化的 SPI 总线，并注册为 LVGL 输入设备 */
void touch_init(spi_host_device_t host);
