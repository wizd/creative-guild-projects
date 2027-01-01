#ifndef AQUAGUARD_POWER_H
#define AQUAGUARD_POWER_H

#include "aquaguard_types.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    double standby_ua;            /* Deep sleep current in microamps */
    double heartbeat_ma;          /* Average Wi-Fi heartbeat TX current in mA */
    double heartbeat_duration_s;  /* Active duration per daily heartbeat in seconds */
    double battery_mah;           /* Nominal cell capacity (series AAA does NOT add mAh) */
    double usable_fraction;       /* Derating factor e.g. 0.80 */
} ag_power_budget_t;

uint8_t ag_battery_mv_to_pct(uint16_t mv, ag_battery_type_t type);
bool ag_battery_is_low(uint16_t mv, ag_battery_type_t type);
double ag_power_avg_current_ua(const ag_power_budget_t *budget, uint32_t heartbeat_interval_sec);
double ag_power_estimated_days(const ag_power_budget_t *budget, uint32_t heartbeat_interval_sec);

#ifdef __cplusplus
}
#endif

#endif /* AQUAGUARD_POWER_H */
