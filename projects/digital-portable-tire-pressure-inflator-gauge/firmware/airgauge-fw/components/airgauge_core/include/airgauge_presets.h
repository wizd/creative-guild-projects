#ifndef AIRGAUGE_PRESETS_H
#define AIRGAUGE_PRESETS_H

#include "airgauge_units.h"
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define AIRGAUGE_FACTORY_PRESET_COUNT 5
#define AIRGAUGE_MAX_PRESETS          16
#define AIRGAUGE_PRESET_NAME_LEN      32

typedef enum {
    AIRGAUGE_PRESET_SEDAN = 0,
    AIRGAUGE_PRESET_SUV = 1,
    AIRGAUGE_PRESET_ROAD_BIKE = 2,
    AIRGAUGE_PRESET_MTB = 3,
    AIRGAUGE_PRESET_BASKETBALL = 4
} airgauge_factory_preset_id_t;

typedef struct {
    char name[AIRGAUGE_PRESET_NAME_LEN];
    double target_kpa;
    double min_kpa;
    double max_kpa;
    airgauge_unit_t preferred_unit;
    bool is_factory;
} airgauge_preset_t;

typedef struct {
    airgauge_preset_t items[AIRGAUGE_MAX_PRESETS];
    size_t count;
    size_t active_index;
} airgauge_preset_store_t;

void airgauge_presets_init_factory(airgauge_preset_store_t *store);
const airgauge_preset_t *airgauge_presets_active(const airgauge_preset_store_t *store);
bool airgauge_presets_select(airgauge_preset_store_t *store, size_t index);
size_t airgauge_presets_cycle_next(airgauge_preset_store_t *store);
bool airgauge_presets_set_target_kpa(airgauge_preset_store_t *store, double target_kpa);
bool airgauge_presets_add_custom(airgauge_preset_store_t *store,
                                 const char *name,
                                 double target_kpa,
                                 double min_kpa,
                                 double max_kpa,
                                 airgauge_unit_t unit);

#ifdef __cplusplus
}
#endif

#endif /* AIRGAUGE_PRESETS_H */
