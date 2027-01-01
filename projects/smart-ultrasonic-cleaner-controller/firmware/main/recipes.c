#include "recipes.h"
#include <math.h>

static const ct_recipe_t k_builtin_recipes[CT_RECIPE_COUNT_BUILTIN] = {
    {
        .id = 0,
        .slug = "glasses-gentle",
        .name = "Glasses / Lenses",
        .duration_s = 180u,
        .degas_mode = CT_DEGAS_NONE,
        .degas_on_ms = 0u,
        .degas_off_ms = 0u,
        .stage1_duration_s = 0u,
        .stage2_on_ms = 0u,
        .stage2_off_ms = 0u,
        .heater_enabled = false,
        .target_temp_c = 25.0f,
        .max_allowed_temp_c = 35.0f,
    },
    {
        .id = 1,
        .slug = "pcb-flux-degas",
        .name = "PCB Flux Degas",
        .duration_s = 300u,
        .degas_mode = CT_DEGAS_PULSE,
        .degas_on_ms = 3000u,
        .degas_off_ms = 1000u,
        .stage1_duration_s = 0u,
        .stage2_on_ms = 0u,
        .stage2_off_ms = 0u,
        .heater_enabled = true,
        .target_temp_c = 40.0f,
        .max_allowed_temp_c = 50.0f,
    },
    {
        .id = 2,
        .slug = "metal-nozzle-45c",
        .name = "Metal Band/Nozzle",
        .duration_s = 480u,
        .degas_mode = CT_DEGAS_PULSE,
        .degas_on_ms = 4000u,
        .degas_off_ms = 1000u,
        .stage1_duration_s = 0u,
        .stage2_on_ms = 0u,
        .stage2_off_ms = 0u,
        .heater_enabled = true,
        .target_temp_c = 45.0f,
        .max_allowed_temp_c = 55.0f,
    },
    {
        .id = 3,
        .slug = "sla-resin-wash",
        .name = "SLA Resin Wash",
        .duration_s = 360u,
        .degas_mode = CT_DEGAS_PULSE,
        .degas_on_ms = 5000u,
        .degas_off_ms = 2000u,
        .stage1_duration_s = 0u,
        .stage2_on_ms = 0u,
        .stage2_off_ms = 0u,
        .heater_enabled = false,
        .target_temp_c = 25.0f,
        .max_allowed_temp_c = 40.0f,
    },
    {
        .id = 4,
        .slug = "jewelry-deep-clean",
        .name = "Jewelry Deep Clean",
        .duration_s = 600u,
        .degas_mode = CT_DEGAS_TWO_STAGE,
        .degas_on_ms = 3000u,
        .degas_off_ms = 1000u,
        .stage1_duration_s = 120u,
        .stage2_on_ms = 5000u,
        .stage2_off_ms = 1000u,
        .heater_enabled = true,
        .target_temp_c = 50.0f,
        .max_allowed_temp_c = 58.0f,
    },
};

const ct_recipe_t *ct_recipes_get_builtin(size_t index) {
    if (index >= CT_RECIPE_COUNT_BUILTIN) {
        return NULL;
    }
    return &k_builtin_recipes[index];
}

size_t ct_recipes_builtin_count(void) {
    return CT_RECIPE_COUNT_BUILTIN;
}

bool ct_recipe_validate(const ct_recipe_t *recipe) {
    if (recipe == NULL) {
        return false;
    }
    if (recipe->duration_s < CT_MIN_DURATION_S || recipe->duration_s > CT_MAX_DURATION_S) {
        return false;
    }
    if (!isfinite(recipe->target_temp_c) || !isfinite(recipe->max_allowed_temp_c)) {
        return false;
    }
    if (recipe->target_temp_c < 10.0f || recipe->target_temp_c > CT_TEMP_MAX_SETPOINT_C) {
        return false;
    }
    if (recipe->max_allowed_temp_c > CT_TEMP_MAX_SETPOINT_C ||
        recipe->target_temp_c > recipe->max_allowed_temp_c) {
        return false;
    }
    if (recipe->degas_mode == CT_DEGAS_PULSE || recipe->degas_mode == CT_DEGAS_TWO_STAGE) {
        if (recipe->degas_on_ms < 500u || recipe->degas_off_ms < 500u) {
            return false;
        }
    }
    if (recipe->degas_mode == CT_DEGAS_TWO_STAGE) {
        if (recipe->stage2_on_ms < 500u || recipe->stage2_off_ms < 500u) {
            return false;
        }
    }
    return true;
}
