/* Renders every OLED page as PBM so the layout can be inspected without hardware. */
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "ui.h"

static history_t h;

int main(int argc, char **argv)
{
    const char *dir = argc > 1 ? argv[1] : ".";
    sample_t s = {{23.4f, 56.7f, 1013.2f, 38, 1240, 63}, 25, 44};
    for (int i = 0; i <= HIST_POINTS; i++) {
        float t = i * 6.2832f / HIST_POINTS;
        sample_t p = {{22 + 3 * sinf(t), 55 - 10 * sinf(t), 1012 + 2 * cosf(t), 30 + 20 * sinf(3 * t),
                       fmaxf(0, 900 * sinf(t)), 60 + 20 * sinf(3 * t)}, 0, 0};
        history_add(&h, &p, (uint32_t)i * HIST_STEP_S);
    }
    ui_status_t st = {"MyHomeWiFi", "192.168.1.42", "envmon", "1.0.0", "7KQ2MX9A", false, true, true, 0};
    ui_status_t ap = {"EnvMon-A1B2C3", "192.168.4.1", "envmon", "1.0.0", "7KQ2MX9A", true, false, false, 0};
    ui_status_t hold = st;
    hold.hold_s = 3;
    sample_t none;
    for (int c = 0; c < CH_COUNT; c++) none.v[c] = NAN;
    sample_t max = {{-12.3f, 100, 1084.8f, 1000, 54612, 500}, 0, 0};
    gfx_t g;
    for (int i = 0; i < UI_PAGE_COUNT + 6; i++) {
        if (i < UI_PAGE_COUNT) ui_render(&g, i, &s, &h, &st);
        else if (i == UI_PAGE_COUNT) ui_render(&g, UI_PAGE_SYSTEM, &s, &h, &ap);
        else if (i == UI_PAGE_COUNT + 1) ui_render(&g, UI_PAGE_SYSTEM, &s, &h, &hold);
        else if (i == UI_PAGE_COUNT + 2) ui_render(&g, CH_PM25, &none, &h, &ap);
        else ui_render(&g, (int[]){CH_PRES, CH_LUX, CH_AQI}[i - UI_PAGE_COUNT - 3], &max, &h, &ap);
        char path[256];
        snprintf(path, sizeof path, "%s/oled_%02d.pbm", dir, i);
        FILE *f = fopen(path, "wb");
        if (!f) return 1;
        fprintf(f, "P1\n%d %d\n", GFX_W, GFX_H);
        for (int y = 0; y < GFX_H; y++) {
            for (int x = 0; x < GFX_W; x++) fputc(g.px[y / 8 * GFX_W + x] >> (y & 7) & 1 ? '1' : '0', f);
            fputc('\n', f);
        }
        fclose(f);
    }
    return 0;
}
