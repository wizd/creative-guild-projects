#ifndef AIRGAUGE_UNITS_H
#define AIRGAUGE_UNITS_H

#include <stdbool.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

#define AIRGAUGE_KPA_PER_PSI    6.894757293168
#define AIRGAUGE_KPA_PER_BAR    100.0
#define AIRGAUGE_KPA_PER_KGCM2  98.0665
#define AIRGAUGE_MAX_KPA        1000.0

typedef enum {
    AIRGAUGE_UNIT_PSI = 0,
    AIRGAUGE_UNIT_BAR = 1,
    AIRGAUGE_UNIT_KPA = 2,
    AIRGAUGE_UNIT_KG_CM2 = 3,
    AIRGAUGE_UNIT_COUNT = 4
} airgauge_unit_t;

double airgauge_to_kpa(double value, airgauge_unit_t unit);
double airgauge_from_kpa(double kpa, airgauge_unit_t unit);
double airgauge_convert(double value, airgauge_unit_t from, airgauge_unit_t to);
const char *airgauge_unit_label(airgauge_unit_t unit);
int airgauge_unit_decimals(airgauge_unit_t unit);
double airgauge_unit_step_kpa(airgauge_unit_t unit);
void airgauge_format_pressure(double kpa, airgauge_unit_t unit, char *buf, size_t buf_len);

#ifdef __cplusplus
}
#endif

#endif /* AIRGAUGE_UNITS_H */
