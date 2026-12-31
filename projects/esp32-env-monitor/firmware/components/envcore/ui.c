#include "ui.h"
#include <math.h>
#include <stdio.h>

static const struct { const char *title, *unit; int dec; } page_info[CH_COUNT] = {
    {"温度", "℃", 1}, {"湿度", "%", 1}, {"气压", "hPa", 1}, {"PM2.5", "μg/m³", 0}, {"光照", "lx", 0}, {"AQI", "", 0},
};
static const char *const level_name[] = {"--", "优", "良", "轻度", "中度", "重度", "严重"};

int ui_next_page(int page, int steps)
{
    int p = (page + steps) % UI_PAGE_COUNT;
    return p < 0 ? p + UI_PAGE_COUNT : p;
}

/* 24 h min/max sparkline across the full width, y 48..63. */
static void sparkline(gfx_t *g, const history_t *h, channel_t ch)
{
    float lo, hi;
    if (!history_range(h, ch, &lo, &hi)) return;
    float span = hi - lo;
    static const float min_span[CH_COUNT] = {1, 2, 1, 5, 10, 10};
    if (span < min_span[ch]) {
        lo -= (min_span[ch] - span) / 2;
        span = min_span[ch];
    }
    int prev = -1;
    for (int x = 0; x < GFX_W; x++) {
        /* newest point at the right edge; the left edge is always 24 h ago */
        int a = x * HIST_POINTS / GFX_W - (HIST_POINTS - h->count);
        int b = (x + 1) * HIST_POINTS / GFX_W - (HIST_POINTS - h->count);
        float sum = 0;
        int n = 0;
        for (int i = a; i < b; i++) {
            float v = history_get(h, ch, i);
            if (!isnan(v)) { sum += v; n++; }
        }
        if (!n) { prev = -1; continue; }
        int y = 63 - (int)lroundf((sum / n - lo) / span * 15.0f);
        int y0 = prev < 0 ? y : prev;
        for (int k = y0 < y ? y0 : y; k <= (y0 < y ? y : y0); k++) gfx_pixel(g, x, k);
        prev = y;
    }
}

static void render_system(gfx_t *g, const ui_status_t *st)
{
    char l[48];
    int y = 0;
    gfx_text(g, &font_label, 0, y, st->ap_mode ? "热点配网" : "系统");
    int w = gfx_width(&font_small, st->version);
    gfx_text(g, &font_small, GFX_W - w, 4, st->version);
    gfx_hline(g, 0, GFX_W - 1, 17);
    y = 20;
    if (st->hold_s > 0) {
        snprintf(l, sizeof l, "Factory reset in %d s", st->hold_s);
        gfx_text(g, &font_small, 0, y + 12, l);
        gfx_text(g, &font_small, 0, y + 22, "Release to cancel");
        return;
    }
    snprintf(l, sizeof l, "%s %.16s", st->ap_mode ? "AP" : "WiFi", st->ssid);
    gfx_text(g, &font_small, 0, y, l);
    snprintf(l, sizeof l, "%s%.24s", st->ap_mode ? "http://" : "", st->ip);
    gfx_text(g, &font_small, 0, y + 9, l);
    snprintf(l, sizeof l, "%.20s.local", st->host);
    gfx_text(g, &font_small, 0, y + 18, l);
    snprintf(l, sizeof l, "MQTT %s", st->mqtt_up ? "OK" : "--");
    gfx_text(g, &font_small, 0, y + 27, l);
    snprintf(l, sizeof l, "Code %s", st->admin_code);
    gfx_text(g, &font_small, 0, y + 36, l);
}

void ui_render(gfx_t *g, int page, const sample_t *s, const history_t *h, const ui_status_t *st)
{
    gfx_clear(g);
    if (page >= CH_COUNT) {
        render_system(g, st);
        return;
    }
    char l[24];
    gfx_text(g, &font_label, 0, 0, page_info[page].title);
    if (st->ap_mode || !st->wifi_up) {
        const char *t = st->ap_mode ? "AP" : "no WiFi";
        gfx_text(g, &font_small, GFX_W - gfx_width(&font_small, t), 0, t);
    }
    float v = s->v[page];
    const char *unit = page_info[page].unit;
    if (page == CH_AQI) unit = level_name[aqi_level(isnan(v) ? -1 : (int)lroundf(v))];
    if (isnan(v)) snprintf(l, sizeof l, "--");
    else snprintf(l, sizeof l, "%.*f", page_info[page].dec, v);
    int uw = gfx_width(&font_label, unit), vw = gfx_width(&font_big, l);
    if (vw + uw + 3 <= GFX_W) {
        int x = gfx_text(g, &font_big, (GFX_W - vw - uw - 3) / 2, 16, l);
        gfx_text(g, &font_label, x + 3, 28, unit);
    } else { /* too wide for one row: unit goes next to the title */
        gfx_text(g, &font_big, (GFX_W - vw) / 2, 16, l);
        gfx_text(g, &font_label, gfx_width(&font_label, page_info[page].title) + 6, 0, unit);
    }
    sparkline(g, h, (channel_t)page);
}
