#include <stdio.h>
#include <string.h>

#include "board.h"

const char *const BOARD_WEEKDAYS[7] = {"一", "二", "三", "四", "五", "六", "日"};

/** 读一个 UTF-8 字符，返回字节数；非法序列返回 0 */
static int utf8_next(const char *s, uint32_t *cp)
{
    const uint8_t *p = (const uint8_t *)s;
    int n = p[0] < 0x80 ? 1 : (p[0] >> 5) == 6 ? 2 : (p[0] >> 4) == 14 ? 3 : (p[0] >> 3) == 30 ? 4 : 0;
    if (n == 0) return 0;
    *cp = n == 1 ? p[0] : p[0] & (0x7F >> n);
    for (int i = 1; i < n; i++) {
        if ((p[i] & 0xC0) != 0x80) return 0;
        *cp = *cp << 6 | (p[i] & 0x3F);
    }
    return n;
}

static bool is_emoji(uint32_t c)
{
    return c >= 0x1F000 || (c >= 0x2600 && c <= 0x27BF) || (c >= 0xFE00 && c <= 0xFE0F) || c == 0x200D || c == 0x20E3;
}

void board_copy_text(char *dst, size_t size, const char *src)
{
    size_t used = 0;
    while (*src) {
        uint32_t cp;
        int n = utf8_next(src, &cp);
        if (n == 0) {
            src++;
            continue;
        }
        if (!is_emoji(cp) && !(cp == ' ' && used == 0)) {
            if (used + n >= size) break;
            memcpy(dst + used, src, n);
            used += n;
        }
        src += n;
    }
    while (used > 0 && dst[used - 1] == ' ') used--;
    dst[used] = 0;
}

/** 公历日期到天数（Howard Hinnant 的 days_from_civil） */
static bool day_number(const char *s, int *y, int *m, int *d, int32_t *days)
{
    if (sscanf(s, "%4d-%2d-%2d", y, m, d) != 3) return false;
    int yy = *y - (*m <= 2);
    int era = yy / 400, yoe = yy - era * 400;
    int doy = (153 * (*m + (*m > 2 ? -3 : 9)) + 2) / 5 + *d - 1;
    *days = era * 146097 + yoe * 365 + yoe / 4 - yoe / 100 + doy;
    return true;
}

due_tone_t board_due_text(const char *due, const char *today, char *out, size_t size)
{
    int y, m, d, ty, tm, td;
    int32_t a, b;
    out[0] = 0;
    if (!day_number(due, &y, &m, &d, &a) || !day_number(today, &ty, &tm, &td, &b)) return DUE_NONE;

    const char *late = a < b ? "到期" : "";
    if (a == b) snprintf(out, size, "今天");
    else if (a == b + 1) snprintf(out, size, "明天");
    else if (a == b - 1) snprintf(out, size, "昨天到期");
    else if (y == ty) snprintf(out, size, "%d月%d日%s", m, d, late);
    else snprintf(out, size, "%d年%d月%d日%s", y, m, d, late);
    return a < b ? DUE_LATE : a == b ? DUE_TODAY : DUE_LATER;
}

bool board_ws_url(const char *server, char *out, size_t size)
{
    const char *scheme, *host;
    if (strncmp(server, "http://", 7) == 0) {
        scheme = "ws";
        host = server + 7;
    } else if (strncmp(server, "https://", 8) == 0) {
        scheme = "wss";
        host = server + 8;
    } else {
        return false;
    }
    size_t len = strlen(host);
    while (len > 0 && host[len - 1] == '/') len--;
    if (len == 0 || strcspn(host, "/?#@ ") < len) return false;
    int n = snprintf(out, size, "%s://%.*s/ws?client=device", scheme, (int)len, host);
    return n > 0 && (size_t)n < size;
}

static int hex(char c)
{
    if (c >= '0' && c <= '9') return c - '0';
    c |= 0x20;
    return c >= 'a' && c <= 'f' ? c - 'a' + 10 : -1;
}

bool board_form_field(const char *body, const char *name, char *out, size_t size)
{
    size_t name_len = strlen(name);
    const char *p = body;
    while (strncmp(p, name, name_len) != 0 || p[name_len] != '=') {
        p = strchr(p, '&');
        if (!p) return false;
        p++;
    }
    size_t used = 0;
    for (p += name_len + 1; *p && *p != '&'; p++) {
        int c = *p == '+' ? ' ' : (uint8_t)*p;
        if (c == '%') {
            int hi = hex(p[1]), lo = hi < 0 ? -1 : hex(p[2]);
            if (lo < 0) return false;
            c = hi << 4 | lo;
            p += 2;
        }
        // 令牌会拼进 HTTP 头，换行等控制字符一律拒绝
        if (c < 0x20 || c == 0x7F || used + 1 >= size) return false;
        out[used++] = c;
    }
    out[used] = 0;
    return true;
}
