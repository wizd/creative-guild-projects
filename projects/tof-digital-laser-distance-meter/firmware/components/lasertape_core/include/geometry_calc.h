#ifndef LASERTAPE_GEOMETRY_CALC_H
#define LASERTAPE_GEOMETRY_CALC_H

#include <stdbool.h>
#include "lasertape_types.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    float value;
    bool valid;
} lt_calc_result_t;

typedef struct {
    float horizontal_mm;
    float vertical_mm;
    bool valid;
} lt_tilt_proj_t;

/** Add front (0mm), rear (+88mm), or tripod (+44mm) casing datum offset. */
float lt_apply_datum_offset(float raw_distance_mm, lt_datum_t datum);

/** Compute rectangle area in square meters (m^2) from two lengths in mm. */
lt_calc_result_t lt_calc_area_m2(float length_mm, float width_mm);

/** Compute rectangular prism volume in cubic meters (m^3) from three lengths in mm. */
lt_calc_result_t lt_calc_volume_m3(float length_mm, float width_mm, float height_mm);

/**
 * Single Pythagoras indirect height: h = sqrt(hypotenuse^2 - horizontal^2).
 * Returns valid=false when hypotenuse <= horizontal or either <= 0.
 */
lt_calc_result_t lt_calc_pythagoras_single(float hypotenuse_mm, float horizontal_mm);

/**
 * Double Pythagoras indirect height (target spanning above and below horizontal line):
 * h = sqrt(hyp_upper^2 - horizontal^2) + sqrt(hyp_lower^2 - horizontal^2).
 */
lt_calc_result_t lt_calc_pythagoras_double(
    float hyp_upper_mm,
    float hyp_lower_mm,
    float horizontal_mm
);

/** Project sloped laser distance into horizontal run and vertical rise using pitch angle (deg). */
lt_tilt_proj_t lt_calc_tilt_projection(float distance_mm, float pitch_deg);

#ifdef __cplusplus
}
#endif

#endif /* LASERTAPE_GEOMETRY_CALC_H */
