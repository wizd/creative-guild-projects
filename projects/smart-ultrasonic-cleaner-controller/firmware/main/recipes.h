#ifndef CLEANTIMER_RECIPES_H
#define CLEANTIMER_RECIPES_H

#include "cleantimer_types.h"
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

const ct_recipe_t *ct_recipes_get_builtin(size_t index);
size_t ct_recipes_builtin_count(void);
bool ct_recipe_validate(const ct_recipe_t *recipe);

#ifdef __cplusplus
}
#endif

#endif /* CLEANTIMER_RECIPES_H */
