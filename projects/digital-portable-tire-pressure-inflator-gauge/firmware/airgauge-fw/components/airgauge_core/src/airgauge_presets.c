#include "airgauge_presets.h"
#include <string.h>

static double clamp_val(double v, double lo, double hi) {
    if (v < lo) return lo;
    if (v > hi) return hi;
    return v;
}

void airgauge_presets_init_factory(airgauge_preset_store_t *store) {
    if (!store) return;
    memset(store, 0, sizeof(*store));

    const struct {
        const char *name;
        double psi;
        double min_psi;
        double max_psi;
    } defaults[AIRGAUGE_FACTORY_PRESET_COUNT] = {
        { "Sedan",      36.0, 20.0,  50.0 },
        { "SUV",        38.0, 25.0,  55.0 },
        { "Road Bike",  85.0, 60.0, 120.0 },
        { "MTB",        40.0, 20.0,  65.0 },
        { "Basketball",  8.0,  4.0,  15.0 },
    };

    for (size_t i = 0; i < AIRGAUGE_FACTORY_PRESET_COUNT; ++i) {
        airgauge_preset_t *p = &store->items[i];
        strncpy(p->name, defaults[i].name, AIRGAUGE_PRESET_NAME_LEN - 1);
        p->name[AIRGAUGE_PRESET_NAME_LEN - 1] = '\0';
        p->target_kpa = airgauge_to_kpa(defaults[i].psi, AIRGAUGE_UNIT_PSI);
        p->min_kpa = airgauge_to_kpa(defaults[i].min_psi, AIRGAUGE_UNIT_PSI);
        p->max_kpa = airgauge_to_kpa(defaults[i].max_psi, AIRGAUGE_UNIT_PSI);
        p->preferred_unit = AIRGAUGE_UNIT_PSI;
        p->is_factory = true;
    }
    store->count = AIRGAUGE_FACTORY_PRESET_COUNT;
    store->active_index = 0;
}

const airgauge_preset_t *airgauge_presets_active(const airgauge_preset_store_t *store) {
    if (!store || store->count == 0) return NULL;
    return &store->items[store->active_index % store->count];
}

bool airgauge_presets_select(airgauge_preset_store_t *store, size_t index) {
    if (!store || index >= store->count) return false;
    store->active_index = index;
    return true;
}

size_t airgauge_presets_cycle_next(airgauge_preset_store_t *store) {
    if (!store || store->count == 0) return 0;
    store->active_index = (store->active_index + 1) % store->count;
    return store->active_index;
}

bool airgauge_presets_set_target_kpa(airgauge_preset_store_t *store, double target_kpa) {
    if (!store || store->count == 0) return false;
    airgauge_preset_t *p = &store->items[store->active_index];
    p->target_kpa = clamp_val(target_kpa, p->min_kpa, p->max_kpa);
    return true;
}

bool airgauge_presets_add_custom(airgauge_preset_store_t *store,
                                 const char *name,
                                 double target_kpa,
                                 double min_kpa,
                                 double max_kpa,
                                 airgauge_unit_t unit) {
    if (!store || !name || name[0] == '\0' || store->count >= AIRGAUGE_MAX_PRESETS) {
        return false;
    }
    if (min_kpa < 0.0 || max_kpa > AIRGAUGE_MAX_KPA || min_kpa >= max_kpa) {
        return false;
    }
    airgauge_preset_t *p = &store->items[store->count];
    strncpy(p->name, name, AIRGAUGE_PRESET_NAME_LEN - 1);
    p->name[AIRGAUGE_PRESET_NAME_LEN - 1] = '\0';
    p->min_kpa = min_kpa;
    p->max_kpa = max_kpa;
    p->target_kpa = clamp_val(target_kpa, min_kpa, max_kpa);
    p->preferred_unit = (unit < AIRGAUGE_UNIT_COUNT) ? unit : AIRGAUGE_UNIT_PSI;
    p->is_factory = false;
    store->count++;
    return true;
}
