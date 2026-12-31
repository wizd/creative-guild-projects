#pragma once
#include <stdbool.h>
#include <stdint.h>

/* The PMS5003 laser is rated for about 8000 h. Duty cycling stretches that. */
#define PM_WARMUP_S 30
#define PM_MEASURE_S 30

typedef struct { bool fan_on; bool data_ok; } pm_duty_t;

/* period_min = 0: always on. Otherwise run 60 s (30 warm-up + 30 measuring) every period_min minutes. */
pm_duty_t pm_duty_at(uint32_t uptime_s, uint32_t period_min);
