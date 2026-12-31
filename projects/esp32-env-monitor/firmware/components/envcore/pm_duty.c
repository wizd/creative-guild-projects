#include "pm_duty.h"

pm_duty_t pm_duty_at(uint32_t t, uint32_t period_min)
{
    if (period_min > 1) t %= period_min * 60;
    else return (pm_duty_t){true, t >= PM_WARMUP_S};
    return (pm_duty_t){t < PM_WARMUP_S + PM_MEASURE_S, t >= PM_WARMUP_S && t < PM_WARMUP_S + PM_MEASURE_S};
}
