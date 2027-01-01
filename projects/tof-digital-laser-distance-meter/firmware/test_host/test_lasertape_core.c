#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "ble_protocol.h"
#include "geometry_calc.h"
#include "kalman_filter.h"
#include "level_bubble.h"

static int g_passed = 0;
static int g_failed = 0;

#define ASSERT_TRUE(cond, msg) do { \
    if (!(cond)) { \
        fprintf(stderr, "FAIL [%s:%d]: %s\n", __FILE__, __LINE__, (msg)); \
        g_failed++; \
        return; \
    } \
} while (0)

#define ASSERT_NEAR(actual, expected, tol, msg) do { \
    float _a = (actual); \
    float _e = (expected); \
    if (fabsf(_a - _e) > (tol)) { \
        fprintf(stderr, "FAIL [%s:%d]: %s (got %.4f, expected %.4f +/- %.4f)\n", \
                __FILE__, __LINE__, (msg), (double)_a, (double)_e, (double)(tol)); \
        g_failed++; \
        return; \
    } \
} while (0)

static void test_kalman_smoothing_and_iqr_outlier_rejection(void) {
    lt_kalman_t kf;
    lt_kalman_init(&kf, 0.08f, 2.5f, 35.0f);

    /* Burst around 2450 mm with two gross multi-path outliers (120 mm & 5900 mm) */
    const float burst1[] = {2449.0f, 2451.0f, 120.0f, 2450.2f, 2449.8f, 5900.0f, 2450.5f, 2449.5f};
    lt_multisample_result_t r1 = lt_multisample_iqr_kalman(&kf, burst1, 8);
    ASSERT_TRUE(r1.valid, "burst1 should be valid");
    ASSERT_TRUE(r1.accepted_count == 6U, "IQR should reject both extreme outliers");
    ASSERT_NEAR(r1.filtered_mm, 2450.0f, 1.0f, "filtered distance should center on 2450 mm");

    /* Feed 10 noisy frames around 2450 mm and confirm variance shrinks */
    const float noisy[] = {2453.0f, 2447.0f, 2452.0f, 2448.0f, 2451.0f, 2449.0f, 2451.5f, 2448.5f};
    float est = r1.filtered_mm;
    for (size_t i = 0; i < 8; ++i) {
        est = lt_kalman_update(&kf, noisy[i]);
    }
    ASSERT_NEAR(est, 2450.0f, 1.5f, "Kalman should damp +/-3mm jitter");

    /* Step jump > 35 mm should trigger fast re-lock instead of lagging */
    float jumped = lt_kalman_update(&kf, 4120.0f);
    ASSERT_NEAR(jumped, 4120.0f, 0.1f, "Kalman innovation gate must re-lock on target change");

    /* Out-of-range burst must report invalid */
    const float bad[] = {2.0f, 7500.0f, -10.0f};
    lt_multisample_result_t r_bad = lt_multisample_iqr_kalman(&kf, bad, 3);
    ASSERT_TRUE(!r_bad.valid, "out-of-range samples must return valid=false");

    g_passed++;
}

static void test_datum_and_geometry_calculations(void) {
    /* Front / Rear / Tripod datum offsets */
    ASSERT_NEAR(lt_apply_datum_offset(1000.0f, LT_DATUM_FRONT), 1000.0f, 1e-4f, "front datum = +0mm");
    ASSERT_NEAR(lt_apply_datum_offset(1000.0f, LT_DATUM_REAR), 1088.0f, 1e-4f, "rear datum = +88mm");
    ASSERT_NEAR(lt_apply_datum_offset(1000.0f, LT_DATUM_TRIPOD), 1044.0f, 1e-4f, "tripod datum = +44mm");

    /* Area: 4200mm x 3500mm = 14.70 m^2 */
    lt_calc_result_t area = lt_calc_area_m2(4200.0f, 3500.0f);
    ASSERT_TRUE(area.valid, "area should be valid");
    ASSERT_NEAR(area.value, 14.70f, 1e-4f, "4.2m x 3.5m = 14.70 m^2");
    ASSERT_TRUE(!lt_calc_area_m2(-10.0f, 1000.0f).valid, "negative length invalid");

    /* Volume: 4000mm x 3000mm x 2800mm = 33.60 m^3 */
    lt_calc_result_t vol = lt_calc_volume_m3(4000.0f, 3000.0f, 2800.0f);
    ASSERT_TRUE(vol.valid, "volume should be valid");
    ASSERT_NEAR(vol.value, 33.60f, 1e-4f, "4m x 3m x 2.8m = 33.60 m^3");

    /* Single Pythagoras: 3-4-5 right triangle (hyp=5000mm, horiz=4000mm -> h=3000mm) */
    lt_calc_result_t p1 = lt_calc_pythagoras_single(5000.0f, 4000.0f);
    ASSERT_TRUE(p1.valid, "single pythagoras valid");
    ASSERT_NEAR(p1.value, 3000.0f, 0.05f, "sqrt(5000^2 - 4000^2) = 3000mm");
    ASSERT_TRUE(!lt_calc_pythagoras_single(3000.0f, 4000.0f).valid, "hyp <= horiz must fail");

    /* Double Pythagoras: upper 5000mm, lower 5000mm, horiz 4000mm -> h = 6000mm */
    lt_calc_result_t p2 = lt_calc_pythagoras_double(5000.0f, 5000.0f, 4000.0f);
    ASSERT_TRUE(p2.valid, "double pythagoras valid");
    ASSERT_NEAR(p2.value, 6000.0f, 0.05f, "double pythagoras sum = 6000mm");

    /* Tilt projection: 2000mm at 30 deg pitch -> horiz=1732.05mm, vert=1000.0mm */
    lt_tilt_proj_t proj = lt_calc_tilt_projection(2000.0f, 30.0f);
    ASSERT_TRUE(proj.valid, "tilt projection valid");
    ASSERT_NEAR(proj.horizontal_mm, 1732.05f, 0.1f, "2000*cos(30)");
    ASSERT_NEAR(proj.vertical_mm, 1000.0f, 0.1f, "2000*sin(30)");

    g_passed++;
}

static void test_digital_level_bubble_precision(void) {
    lt_level_t lvl;
    lt_level_init(&lvl, 0.96f);

    /* Flat level surface: ax=0, ay=0, az=1g */
    lt_level_reading_t flat = lt_level_update(&lvl, 0.0f, 0.0f, 1.0f, 0.0f, 0.0f, 0.02f);
    ASSERT_NEAR(flat.pitch_deg, 0.0f, 0.05f, "flat pitch = 0.0 deg");
    ASSERT_NEAR(flat.roll_deg, 0.0f, 0.05f, "flat roll = 0.0 deg");
    ASSERT_TRUE(flat.level_locked, "flat should trigger level lock");

    /* Tilt 15.3 deg pitch (ax = -sin(15.3), az = cos(15.3)) */
    const float rad = 15.3f * (3.14159265f / 180.0f);
    lt_level_reading_t tilted = {0};
    for (int i = 0; i < 250; ++i) {
        tilted = lt_level_update(&lvl, -sinf(rad), 0.0f, cosf(rad), 0.0f, 0.0f, 0.02f);
    }
    ASSERT_NEAR(tilted.pitch_deg, 15.3f, 0.11f, "converged pitch must match within +/-0.1 deg");
    ASSERT_TRUE(!tilted.level_locked, "15.3 deg tilt must not be level locked");

    /* Zero calibration on inclined reference surface */
    lt_level_set_zero(&lvl);
    lt_level_reading_t zeroed = lt_level_update(&lvl, -sinf(rad), 0.0f, cosf(rad), 0.0f, 0.0f, 0.02f);
    ASSERT_NEAR(zeroed.pitch_deg, 0.0f, 0.1f, "zero-calibrated inclined surface reads 0.0 deg");
    ASSERT_TRUE(zeroed.level_locked, "zeroed reading should report level_locked");

    lt_level_clear_zero(&lvl);
    g_passed++;
}

static void test_ble_and_serial_protocol_codec(void) {
    lt_measurement_frame_t in = {
        .seq = 42,
        .mode = LT_MODE_AREA,
        .datum = LT_DATUM_REAR,
        .distance_mm = 3285.4f,
        .pitch_deg = -1.2f,
        .roll_deg = 0.4f,
        .battery_pct = 87,
        .flags = LT_FLAG_VALID_RANGE | LT_FLAG_LASER_ON,
    };

    uint8_t buf[LT_BLE_FRAME_SIZE];
    ASSERT_TRUE(lt_ble_encode_frame(&in, buf), "BLE encode should succeed");
    ASSERT_TRUE(buf[0] == 'L' && buf[1] == 'T', "BLE header magic must be LT");

    lt_measurement_frame_t out = {0};
    ASSERT_TRUE(lt_ble_decode_frame(buf, &out), "BLE decode should succeed");
    ASSERT_TRUE(out.seq == 42, "seq roundtrip");
    ASSERT_TRUE(out.mode == LT_MODE_AREA, "mode roundtrip");
    ASSERT_TRUE(out.datum == LT_DATUM_REAR, "datum roundtrip");
    ASSERT_NEAR(out.distance_mm, 3285.4f, 0.05f, "distance roundtrip");
    ASSERT_NEAR(out.pitch_deg, -1.2f, 0.05f, "pitch roundtrip");
    ASSERT_NEAR(out.roll_deg, 0.4f, 0.05f, "roll roundtrip");
    ASSERT_TRUE(out.battery_pct == 87, "battery roundtrip");
    ASSERT_TRUE(out.flags == in.flags, "flags roundtrip");

    /* Corrupt 1 bit and ensure CRC-8 rejects the frame */
    buf[7] ^= 0x01U;
    ASSERT_TRUE(!lt_ble_decode_frame(buf, &out), "corrupted CRC must be rejected");

    /* Serial JSON output formatting */
    char json[256];
    size_t len = lt_serial_format_json(&in, json, sizeof(json));
    ASSERT_TRUE(len > 30U, "serial JSON non-empty");
    ASSERT_TRUE(strstr(json, "\"distance_mm\":3285.4") != NULL, "JSON contains distance_mm");
    ASSERT_TRUE(strstr(json, "\"datum\":\"rear\"") != NULL, "JSON contains datum");
    ASSERT_TRUE(strstr(json, "\"pitch_deg\":-1.2") != NULL, "JSON contains pitch_deg");
    ASSERT_TRUE(json[len - 1] == '\n', "JSON line must end with newline");

    g_passed++;
}

int main(void) {
    test_kalman_smoothing_and_iqr_outlier_rejection();
    test_datum_and_geometry_calculations();
    test_digital_level_bubble_precision();
    test_ble_and_serial_protocol_codec();

    printf("LaserTape Core C Unit Tests: %d suites passed, %d assertions failed.\n", g_passed, g_failed);
    return (g_failed == 0) ? EXIT_SUCCESS : EXIT_FAILURE;
}
