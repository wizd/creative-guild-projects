#ifndef APP_CONFIG_H
#define APP_CONFIG_H

/* Firmware semantic version */
#define AQUA_FW_VERSION            "1.0.0"
#define AQUA_HW_REV                "RevA-80x60"

/* Default Thermostat Parameters (Celsius) */
#define AQUA_DEFAULT_TEMP_TARGET_C     25.0f
#define AQUA_DEFAULT_TEMP_HYST_C       0.5f
#define AQUA_DEFAULT_TEMP_ALARM_HI_C   29.0f
#define AQUA_DEFAULT_TEMP_ALARM_LO_C   21.0f
#define AQUA_DEFAULT_TEMP_CRIT_MAX_C   32.0f
#define AQUA_HEATER_MIN_ON_S           30u
#define AQUA_HEATER_MIN_OFF_S          30u

/* Default pH Parameters */
#define AQUA_DEFAULT_PH_ALARM_LO       6.2f
#define AQUA_DEFAULT_PH_ALARM_HI       8.2f
#define AQUA_DEFAULT_PH_MID_MV         1650.0f  /* Virtual ground 1.65V -> pH 6.86 */
#define AQUA_DEFAULT_PH_SLOPE_MV       (-59.16f) /* Ideal Nernst @ 25C (mV/pH) */

/* Default Pump Current Fault Thresholds (INA180A1 20V/V * 0.05 Ohm = 1.0 mV/mA) */
#define AQUA_DEFAULT_PUMP_MIN_MA       80.0f    /* Below while ON -> dry-run / open circuit */
#define AQUA_DEFAULT_PUMP_MAX_MA       2500.0f  /* Above while ON -> stall / overcurrent */
#define AQUA_DEFAULT_PUMP_OFF_LEAK_MA  150.0f   /* Above while OFF -> relay welded / fault */
#define AQUA_PUMP_STARTUP_GRACE_S      3u

/* Default Lighting Schedule (08:00 - 20:00, 30 min sunrise/sunset ramp, 85% max) */
#define AQUA_DEFAULT_LIGHT_ON_MIN      (8u * 60u)
#define AQUA_DEFAULT_LIGHT_OFF_MIN     (20u * 60u)
#define AQUA_DEFAULT_LIGHT_RAMP_MIN    30u
#define AQUA_DEFAULT_LIGHT_MAX_PCT     85u

/* Default Feeder Servo Parameters */
#define AQUA_SERVO_REST_US             600u
#define AQUA_SERVO_DUMP_US             2200u
#define AQUA_SERVO_HOLD_MS             700u
#define AQUA_SERVO_RETURN_MS           700u

/* History ring buffer: 288 samples = 24 hours at 5-minute interval */
#define AQUA_HISTORY_CAPACITY          288u
#define AQUA_HISTORY_INTERVAL_S        300u

/* NVS Namespace */
#define AQUA_NVS_NAMESPACE             "aqua_cfg"

#endif /* APP_CONFIG_H */
