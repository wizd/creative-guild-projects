#include "geometry_calc.h"

#include <math.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

float lt_apply_datum_offset(float raw_distance_mm, lt_datum_t datum) {
    switch (datum) {
        case LT_DATUM_REAR:
            return raw_distance_mm + LT_BODY_LENGTH_MM;
        case LT_DATUM_TRIPOD:
            return raw_distance_mm + LT_TRIPOD_OFFSET_MM;
        case LT_DATUM_FRONT:
        default:
            return raw_distance_mm;
    }
}

lt_calc_result_t lt_calc_area_m2(float length_mm, float width_mm) {
    lt_calc_result_t res = {0.0f, false};
    if (length_mm <= 0.0f || width_mm <= 0.0f || !isfinite(length_mm) || !isfinite(width_mm)) {
        return res;
    }
    res.value = (length_mm * 1e-3f) * (width_mm * 1e-3f);
    res.valid = true;
    return res;
}

lt_calc_result_t lt_calc_volume_m3(float length_mm, float width_mm, float height_mm) {
    lt_calc_result_t res = {0.0f, false};
    if (length_mm <= 0.0f || width_mm <= 0.0f || height_mm <= 0.0f ||
        !isfinite(length_mm) || !isfinite(width_mm) || !isfinite(height_mm)) {
        return res;
    }
    res.value = (length_mm * 1e-3f) * (width_mm * 1e-3f) * (height_mm * 1e-3f);
    res.valid = true;
    return res;
}

lt_calc_result_t lt_calc_pythagoras_single(float hypotenuse_mm, float horizontal_mm) {
    lt_calc_result_t res = {0.0f, false};
    if (hypotenuse_mm <= 0.0f || horizontal_mm <= 0.0f || hypotenuse_mm <= horizontal_mm ||
        !isfinite(hypotenuse_mm) || !isfinite(horizontal_mm)) {
        return res;
    }
    double diff = (double)hypotenuse_mm * (double)hypotenuse_mm -
                  (double)horizontal_mm * (double)horizontal_mm;
    if (diff <= 0.0) {
        return res;
    }
    res.value = (float)sqrt(diff);
    res.valid = true;
    return res;
}

lt_calc_result_t lt_calc_pythagoras_double(
    float hyp_upper_mm,
    float hyp_lower_mm,
    float horizontal_mm
) {
    lt_calc_result_t res = {0.0f, false};
    lt_calc_result_t upper = lt_calc_pythagoras_single(hyp_upper_mm, horizontal_mm);
    lt_calc_result_t lower = lt_calc_pythagoras_single(hyp_lower_mm, horizontal_mm);
    if (!upper.valid || !lower.valid) {
        return res;
    }
    res.value = upper.value + lower.value;
    res.valid = true;
    return res;
}

lt_tilt_proj_t lt_calc_tilt_projection(float distance_mm, float pitch_deg) {
    lt_tilt_proj_t res = {0.0f, 0.0f, false};
    if (distance_mm <= 0.0f || !isfinite(distance_mm) || !isfinite(pitch_deg) ||
        fabsf(pitch_deg) > 90.0f) {
        return res;
    }
    double rad = (double)pitch_deg * (M_PI / 180.0);
    res.horizontal_mm = (float)((double)distance_mm * cos(rad));
    res.vertical_mm = (float)((double)distance_mm * sin(rad));
    res.valid = true;
    return res;
}
