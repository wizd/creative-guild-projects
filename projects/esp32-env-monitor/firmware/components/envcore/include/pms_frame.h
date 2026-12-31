#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct { uint16_t pm1, pm25, pm10; } pms_data_t; /* ug/m3, atmospheric environment */

typedef struct { uint8_t buf[32]; uint8_t len; uint32_t bad_frames; } pms_parser_t;

/* Feed one UART byte. Returns true when a frame with a valid checksum completed. */
bool pms_feed(pms_parser_t *p, uint8_t byte, pms_data_t *out);
