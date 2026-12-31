// 电阻屏三点校准：屏幕坐标 = 矩阵 × 原始坐标
#pragma once
#include <stdbool.h>
#include <stdint.h>

typedef struct {
    int32_t x, y;
} touch_point_t;

typedef struct {
    float a, b, c, d, e, f;  // x = a*rx + b*ry + c；y = d*rx + e*ry + f
} touch_matrix_t;

/** 三点几乎共线（误触、没按到位）时返回 false */
bool touch_calibrate(const touch_point_t raw[3], const touch_point_t screen[3], touch_matrix_t *out);
touch_point_t touch_map(const touch_matrix_t *m, touch_point_t raw, int32_t width, int32_t height);
