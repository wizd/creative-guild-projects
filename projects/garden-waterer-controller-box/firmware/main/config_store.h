#pragma once

#include <stdbool.h>
#include "garden_types.h"

#ifdef __cplusplus
extern "C" {
#endif

void config_store_set_defaults(garden_config_t *cfg);
bool config_store_validate_and_clamp(garden_config_t *cfg);
bool config_store_init(void);
bool config_store_load(garden_config_t *cfg);
bool config_store_save(const garden_config_t *cfg);
bool config_store_factory_reset(garden_config_t *cfg);

#ifdef __cplusplus
}
#endif
