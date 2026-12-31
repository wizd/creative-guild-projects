#ifndef MAILGUARD_VL53L0X_MIN_H
#define MAILGUARD_VL53L0X_MIN_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

bool mg_vl53l0x_power_and_sample(uint16_t *samples_out, size_t sample_count);

#endif /* MAILGUARD_VL53L0X_MIN_H */
