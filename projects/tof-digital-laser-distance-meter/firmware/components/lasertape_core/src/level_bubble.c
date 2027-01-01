#include "level_bubble.h"
#include "lasertape_types.h"

#include <math.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

static float quantize_tenth(float deg) {
    float q = roundf(deg * 10.0f) / 10.0f;
    return (q == -0.0f) ? 0.0f : q;
}

void lt_level_init(lt_level_t *lvl, float alpha) {
    if (!lvl) {
        return;
    }
    lvl->alpha = (alpha >= 0.0f && alpha <= 1.0f) ? alpha : 0.96f;
    lvl->pitch_deg = 0.0f;
    lvl->roll_deg = 0.0f;
    lvl->pitch_zero_deg = 0.0f;
    lvl->roll_zero_deg = 0.0f;
    lvl->initialized = false;
}

void lt_level_set_zero(lt_level_t *lvl) {
    if (!lvl) {
        return;
    }
    lvl->pitch_zero_deg = lvl->pitch_deg;
    lvl->roll_zero_deg = lvl->roll_deg;
}

void lt_level_clear_zero(lt_level_t *lvl) {
    if (!lvl) {
        return;
    }
    lvl->pitch_zero_deg = 0.0f;
    lvl->roll_zero_deg = 0.0f;
}

lt_level_reading_t lt_level_update(
    lt_level_t *lvl,
    float ax,
    float ay,
    float az,
    float gx_dps,
    float gy_dps,
    float dt_sec
) {
    lt_level_reading_t out = {0.0f, 0.0f, true};
    if (!lvl) {
        return out;
    }

    const float rad2deg = (float)(180.0 / M_PI);
    float acc_roll = atan2f(ay, az) * rad2deg;
    float acc_pitch = atan2f(-ax, sqrtf(ay * ay + az * az)) * rad2deg;

    if (!lvl->initialized || dt_sec <= 0.0f) {
        lvl->pitch_deg = acc_pitch;
        lvl->roll_deg = acc_roll;
        lvl->initialized = true;
    } else {
        float a = lvl->alpha;
        lvl->pitch_deg = a * (lvl->pitch_deg + gy_dps * dt_sec) + (1.0f - a) * acc_pitch;
        lvl->roll_deg = a * (lvl->roll_deg + gx_dps * dt_sec) + (1.0f - a) * acc_roll;
    }

    out.pitch_deg = quantize_tenth(lvl->pitch_deg - lvl->pitch_zero_deg);
    out.roll_deg = quantize_tenth(lvl->roll_deg - lvl->roll_zero_deg);
    out.level_locked = (fabsf(out.pitch_deg) <= LT_LEVEL_LOCK_DEG) &&
                       (fabsf(out.roll_deg) <= LT_LEVEL_LOCK_DEG);
    return out;
}
