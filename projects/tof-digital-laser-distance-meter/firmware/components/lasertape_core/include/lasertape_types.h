#ifndef LASERTAPE_TYPES_H
#define LASERTAPE_TYPES_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define LT_RANGE_MIN_MM       10.0f
#define LT_RANGE_MAX_MM       6000.0f
#define LT_BODY_LENGTH_MM     88.0f
#define LT_TRIPOD_OFFSET_MM   44.0f
#define LT_LEVEL_LOCK_DEG     0.5f
#define LT_ANGLE_STEP_DEG     0.1f

typedef enum {
    LT_MODE_SINGLE = 0,
    LT_MODE_CONTINUOUS = 1,
    LT_MODE_AREA = 2,
    LT_MODE_VOLUME = 3,
    LT_MODE_PYTHAGORAS_SINGLE = 4,
    LT_MODE_PYTHAGORAS_DOUBLE = 5,
    LT_MODE_LEVEL = 6
} lt_mode_t;

typedef enum {
    LT_DATUM_FRONT = 0,   /* 0.0 mm offset from front optical face */
    LT_DATUM_REAR = 1,    /* +88.0 mm offset to rear flush casing edge */
    LT_DATUM_TRIPOD = 2   /* +44.0 mm offset to center tripod/ruler index */
} lt_datum_t;

#define LT_FLAG_LEVEL_LOCKED  (1U << 0)
#define LT_FLAG_LASER_ON      (1U << 1)
#define LT_FLAG_VALID_RANGE   (1U << 2)
#define LT_FLAG_CONTINUOUS    (1U << 3)

typedef struct {
    uint16_t seq;
    lt_mode_t mode;
    lt_datum_t datum;
    float distance_mm;    /* Compensated distance in mm */
    float pitch_deg;      /* -90.0 .. +90.0 deg (0.1 deg resolution) */
    float roll_deg;       /* -180.0 .. +180.0 deg (0.1 deg resolution) */
    uint8_t battery_pct;  /* 0 .. 100 */
    uint8_t flags;        /* LT_FLAG_* bitmask */
} lt_measurement_frame_t;

#ifdef __cplusplus
}
#endif

#endif /* LASERTAPE_TYPES_H */
