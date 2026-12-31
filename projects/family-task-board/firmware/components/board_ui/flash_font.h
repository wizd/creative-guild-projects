#pragma once
#include "lvgl.h"

/** blob 必须一直有效（在 flash 里），不复制 */
void flash_font_init(lv_font_t *font, const uint8_t *blob);
