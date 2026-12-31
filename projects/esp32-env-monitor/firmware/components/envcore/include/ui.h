#pragma once
#include "aqi.h"
#include "gfx.h"
#include "history.h"

/* One page per channel (channel_t order) followed by the system page. */
#define UI_PAGE_SYSTEM CH_COUNT
#define UI_PAGE_COUNT (CH_COUNT + 1)

typedef struct {
    const char *ssid, *ip, *host, *version, *admin_code;
    bool ap_mode, wifi_up, mqtt_up;
    int hold_s; /* >0 while the factory-reset hold is running: seconds left */
} ui_status_t;

int ui_next_page(int page, int steps); /* wraps both ways */
void ui_render(gfx_t *g, int page, const sample_t *s, const history_t *h, const ui_status_t *st);
