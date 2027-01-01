#include "airgauge_units.h"
#include <stdio.h>

double airgauge_to_kpa(double value, airgauge_unit_t unit) {
    switch (unit) {
        case AIRGAUGE_UNIT_PSI:    return value * AIRGAUGE_KPA_PER_PSI;
        case AIRGAUGE_UNIT_BAR:    return value * AIRGAUGE_KPA_PER_BAR;
        case AIRGAUGE_UNIT_KPA:    return value;
        case AIRGAUGE_UNIT_KG_CM2: return value * AIRGAUGE_KPA_PER_KGCM2;
        default:                   return value;
    }
}

double airgauge_from_kpa(double kpa, airgauge_unit_t unit) {
    switch (unit) {
        case AIRGAUGE_UNIT_PSI:    return kpa / AIRGAUGE_KPA_PER_PSI;
        case AIRGAUGE_UNIT_BAR:    return kpa / AIRGAUGE_KPA_PER_BAR;
        case AIRGAUGE_UNIT_KPA:    return kpa;
        case AIRGAUGE_UNIT_KG_CM2: return kpa / AIRGAUGE_KPA_PER_KGCM2;
        default:                   return kpa;
    }
}

double airgauge_convert(double value, airgauge_unit_t from, airgauge_unit_t to) {
    if (from == to) {
        return value;
    }
    return airgauge_from_kpa(airgauge_to_kpa(value, from), to);
}

const char *airgauge_unit_label(airgauge_unit_t unit) {
    switch (unit) {
        case AIRGAUGE_UNIT_PSI:    return "PSI";
        case AIRGAUGE_UNIT_BAR:    return "BAR";
        case AIRGAUGE_UNIT_KPA:    return "kPa";
        case AIRGAUGE_UNIT_KG_CM2: return "kg/cm2";
        default:                   return "PSI";
    }
}

int airgauge_unit_decimals(airgauge_unit_t unit) {
    switch (unit) {
        case AIRGAUGE_UNIT_PSI:    return 1;
        case AIRGAUGE_UNIT_BAR:    return 2;
        case AIRGAUGE_UNIT_KPA:    return 0;
        case AIRGAUGE_UNIT_KG_CM2: return 2;
        default:                   return 1;
    }
}

double airgauge_unit_step_kpa(airgauge_unit_t unit) {
    switch (unit) {
        case AIRGAUGE_UNIT_PSI:    return 0.5 * AIRGAUGE_KPA_PER_PSI;
        case AIRGAUGE_UNIT_BAR:    return 0.05 * AIRGAUGE_KPA_PER_BAR;
        case AIRGAUGE_UNIT_KPA:    return 5.0;
        case AIRGAUGE_UNIT_KG_CM2: return 0.05 * AIRGAUGE_KPA_PER_KGCM2;
        default:                   return 0.5 * AIRGAUGE_KPA_PER_PSI;
    }
}

void airgauge_format_pressure(double kpa, airgauge_unit_t unit, char *buf, size_t buf_len) {
    if (!buf || buf_len == 0) {
        return;
    }
    double val = airgauge_from_kpa(kpa, unit);
    int dec = airgauge_unit_decimals(unit);
    snprintf(buf, buf_len, "%.*f %s", dec, val, airgauge_unit_label(unit));
}
