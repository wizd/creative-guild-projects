// SPDX-License-Identifier: MIT
// Renders the OLED screens on the PC as PBM files, using the firmware code.
#include <stdio.h>
#include <string.h>

#include "screen.h"

static void save(const canvas_t *c, const char *dir, const char *name)
{
    char path[256];
    snprintf(path, sizeof(path), "%s/%s.pbm", dir, name);
    FILE *f = fopen(path, "w");
    if (!f) {
        return;
    }
    fprintf(f, "P1\n%d %d\n", CANVAS_W, CANVAS_H);
    for (int y = 0; y < CANVAS_H; y++) {
        for (int x = 0; x < CANVAS_W; x++) {
            fputs(c->px[y / 8][x] >> (y % 8) & 1 ? "1 " : "0 ", f);
        }
        fputc('\n', f);
    }
    fclose(f);
}

int main(int argc, char **argv)
{
    static uint8_t blob[1 << 20];
    FILE *f = argc > 2 ? fopen(argv[1], "rb") : NULL;
    if (!f) {
        return 2;
    }
    size_t n = fread(blob, 1, sizeof(blob), f);
    fclose(f);
    font_t font;
    if (!font_open(&font, blob, n)) {
        return 3;
    }
    canvas_t c;
    screen_model_t m = {.link = LINK_PAIRING, .device_name = "ESP32 Speaker", .volume = 48, .battery_percent = 82, .speaker_on = true};
    screen_render(&c, &font, &m, 0);
    save(&c, argv[2], "1-pairing");
    m.link = LINK_CONNECTED;
    m.playing = true;
    strcpy(m.title, "夜的第七章 (Live) - 示例曲名");
    strcpy(m.artist, "示例歌手");
    screen_render(&c, &font, &m, 0);
    save(&c, argv[2], "2-playing");
    screen_render(&c, &font, &m, 1500 + 40 * 60);
    save(&c, argv[2], "3-scrolled");
    m.battery_percent = 6;
    m.low_battery = true;
    m.speaker_on = false;
    strcpy(m.title, "Clair de Lune");
    strcpy(m.artist, "Debussy");
    screen_render(&c, &font, &m, 0);
    save(&c, argv[2], "4-low-battery-line-out");
    return 0;
}
