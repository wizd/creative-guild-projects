#pragma once
#include "touch_calib.h"

/** 依次显示三个十字让用户点，直到得到可用的结果。长时间没人点就深睡 */
void calibrate_run(touch_matrix_t *out);
