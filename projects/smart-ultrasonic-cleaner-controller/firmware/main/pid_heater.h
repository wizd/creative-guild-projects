#ifndef CLEANTIMER_PID_HEATER_H
#define CLEANTIMER_PID_HEATER_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    float kp;
    float ki;
    float kd;
    float integral;
    float prev_measurement;
    bool initialized;
    uint32_t window_ms;
    uint32_t window_elapsed_ms;
    uint32_t min_on_ms;
    float last_duty_pct;
} ct_pid_heater_t;

void ct_pid_init(ct_pid_heater_t *pid, float kp, float ki, float kd, uint32_t window_ms);
void ct_pid_reset(ct_pid_heater_t *pid);

/* Returns heater duty percentage in [0.0, 100.0]. */
float ct_pid_update(ct_pid_heater_t *pid, float setpoint_c, float measurement_c, uint32_t dt_ms);

/* Time-proportioning SSR output converter using the current duty_pct. */
bool ct_pid_ssr_output(ct_pid_heater_t *pid, float duty_pct, uint32_t dt_ms);

#ifdef __cplusplus
}
#endif

#endif /* CLEANTIMER_PID_HEATER_H */
