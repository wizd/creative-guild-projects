// SPDX-License-Identifier: MIT
#include "screen.h"

#include <stdio.h>

#include "volume.h"

static void battery_icon(canvas_t *c, int x, int y, uint8_t percent, bool charging)
{
    canvas_rect(c, x, y, 20, 10, false);
    canvas_rect(c, x + 20, y + 3, 2, 4, true);
    canvas_rect(c, x + 2, y + 2, 16 * percent / 100, 6, true);
    if (charging) { // "+" to the left of the icon
        canvas_rect(c, x - 7, y + 4, 5, 1, true);
        canvas_rect(c, x - 5, y + 2, 1, 5, true);
    }
}

static void line(canvas_t *c, const font_t *f, int row, const char *s, uint32_t elapsed)
{
    int off = scroll_offset(text_width(f, s), CANVAS_W, elapsed);
    canvas_text(c, f, -off, row, 0, CANVAS_W, s);
}

void screen_render(canvas_t *c, const font_t *f, const screen_model_t *m, uint32_t now_ms)
{
    static const char *const STATUS[] = {
        [LINK_IDLE] = "未连接",
        [LINK_PAIRING] = "配对中",
        [LINK_SEARCHING] = "回连中",
        [LINK_CONNECTED] = "已连接",
    };
    uint32_t elapsed = now_ms - m->track_since_ms;

    canvas_clear(c);
    const char *status = STATUS[m->link];
    if (m->link == LINK_CONNECTED && m->playing) {
        status = "播放中";
    }
    canvas_text(c, f, 0, 0, 0, 60, status);
    bool blink_off = m->low_battery && (now_ms / 500) % 2;
    if (!blink_off) {
        char pct[8];
        snprintf(pct, sizeof(pct), "%u%%", m->battery_percent);
        canvas_text(c, f, 97 - text_width(f, pct), 0, 60, 98, pct);
        battery_icon(c, 105, 3, m->battery_percent, m->charging);
    }

    if (m->link == LINK_CONNECTED && m->title[0]) {
        line(c, f, 1, m->title, elapsed);
        line(c, f, 2, m->artist, elapsed);
    } else {
        line(c, f, 1, m->device_name, elapsed);
        static const char *const HINT[] = {
            [LINK_IDLE] = "长按播放键配对",
            [LINK_PAIRING] = "请在手机上选择",
            [LINK_SEARCHING] = "长按播放键配对",
            [LINK_CONNECTED] = "等待播放",
        };
        line(c, f, 2, HINT[m->link], elapsed);
    }

    canvas_text(c, f, 0, 3, 0, 32, m->speaker_on ? "音量" : "线路");
    canvas_rect(c, 38, 51, 90, 10, false);
    canvas_rect(c, 40, 53, 86 * m->volume / VOLUME_MAX, 6, true);
}
