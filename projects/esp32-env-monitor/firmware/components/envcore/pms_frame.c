#include "pms_frame.h"
#include <string.h>

/* Drop bytes until the buffer starts with a possible 0x42 0x4D header again. */
static void resync(pms_parser_t *p)
{
    uint8_t i = 1;
    for (; i < p->len; i++) {
        if (p->buf[i] == 0x42 && (i + 1 == p->len || p->buf[i + 1] == 0x4D)) break;
    }
    p->len -= i;
    memmove(p->buf, p->buf + i, p->len);
}

bool pms_feed(pms_parser_t *p, uint8_t byte, pms_data_t *out)
{
    p->buf[p->len++] = byte;
    if ((p->len == 1 && byte != 0x42) || (p->len == 2 && byte != 0x4D)) {
        resync(p);
        return false;
    }
    if (p->len < 32) return false;

    uint16_t sum = 0;
    for (int i = 0; i < 30; i++) sum += p->buf[i];
#define W(i) ((uint16_t)(p->buf[i] << 8 | p->buf[(i) + 1]))
    if (W(2) != 28 || W(30) != sum) {
        p->bad_frames++;
        resync(p);
        return false;
    }
    *out = (pms_data_t){W(10), W(12), W(14)};
#undef W
    p->len = 0;
    return true;
}
