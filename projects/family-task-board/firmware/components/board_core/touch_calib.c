#include "touch_calib.h"

#include <math.h>

bool touch_calibrate(const touch_point_t raw[3], const touch_point_t screen[3], touch_matrix_t *m)
{
    float x0 = raw[0].x, y0 = raw[0].y;
    float x1 = raw[1].x - x0, y1 = raw[1].y - y0;
    float x2 = raw[2].x - x0, y2 = raw[2].y - y0;
    float det = x1 * y2 - x2 * y1;
    // 12 位 ADC 下正常值在百万以上
    if (fabsf(det) < 200000.0f) return false;

    float sx1 = screen[1].x - screen[0].x, sx2 = screen[2].x - screen[0].x;
    float sy1 = screen[1].y - screen[0].y, sy2 = screen[2].y - screen[0].y;
    m->a = (sx1 * y2 - sx2 * y1) / det;
    m->b = (x1 * sx2 - x2 * sx1) / det;
    m->c = screen[0].x - m->a * x0 - m->b * y0;
    m->d = (sy1 * y2 - sy2 * y1) / det;
    m->e = (x1 * sy2 - x2 * sy1) / det;
    m->f = screen[0].y - m->d * x0 - m->e * y0;
    return true;
}

static int32_t clamp(float v, int32_t size)
{
    if (v < 0) return 0;
    if (v > size - 1) return size - 1;
    return (int32_t)lroundf(v);
}

touch_point_t touch_map(const touch_matrix_t *m, touch_point_t raw, int32_t width, int32_t height)
{
    return (touch_point_t){
        clamp(m->a * raw.x + m->b * raw.y + m->c, width),
        clamp(m->d * raw.x + m->e * raw.y + m->f, height),
    };
}
